"""Versão intermediária do Tradutor de Juridiquês via CLI integrado ao Ollama."""

from dataclasses import dataclass
import os
import re
import sys
from typing import Any
from urllib.parse import urlparse

import requests
import urllib3
from dotenv import load_dotenv

PROMPT_SISTEMA = (
    "Você é um assistente especializado em traduzir trechos jurídicos "
    "(\"juridiquês\") de contratos ou termos de uso para linguagem simples e "
    "acessível a uma pessoa comum, em português do Brasil.\n"
    "Regras obrigatórias:\n"
    "1. Responda exatamente em 3 linhas curtas e diretas, sem texto antes ou "
    "depois e sem marcações Markdown (não use **, #, crases ou listas).\n"
    "2. Use exatamente estes 3 rótulos, um por linha:\n"
    "Na prática: <explique em linguagem simples o direito, dever ou regra principal do trecho>\n"
    "Condições e custos: <explique prazos, valores, multas, cobranças ou exigências; se não houver no texto, escreva \"Não mencionados no trecho.\">\n"
    "Ponto de atenção: <destaque o principal risco, impacto ou cuidado antes de aceitar>\n"
    "3. Não invente informações, valores ou cláusulas que não estejam no "
    "trecho fornecido.\n"
    "4. Escreva sem jargão jurídico."
)

AVISO_LEGAL = (
    "Aviso: Esta tradução tem caráter meramente informacional e preliminar "
    "e não substitui orientação jurídica profissional."
)

TIMEOUT_PADRAO_SEGUNDOS = 180


class ErroAplicacao(Exception):
    """Erro base da aplicação exibido de forma amigável ao usuário."""


class ErroConfiguracao(ErroAplicacao):
    """Configuração obrigatória ausente ou com formato inválido."""


class ErroEntrada(ErroAplicacao):
    """Entrada textual ausente ou inválida informada pelo usuário."""


class ErroAutenticacao(ErroAplicacao):
    """Credencial ausente, inválida ou rejeitada pelo servidor."""


class ErroComunicacao(ErroAplicacao):
    """Falha de rede, SSL, timeout ou indisponibilidade do serviço LLM."""


class ErroRespostaInvalida(ErroAplicacao):
    """Resposta do servidor LLM fora do formato esperado ou vazia."""


@dataclass(frozen=True)
class ConfiguracaoLLM:
    """Agrupa as configurações necessárias para acessar o servidor LLM."""

    host: str
    model: str
    verify_ssl: bool
    api_key: str
    require_auth: bool


def _ler_booleano_env(nome: str, padrao: str) -> bool:
    """Lê uma variável booleana ('true'/'false') com validação explícita."""
    valor_bruto = os.getenv(nome)
    valor = (padrao if valor_bruto is None or not valor_bruto.strip() else valor_bruto).strip().lower()
    if valor not in ("true", "false"):
        raise ErroConfiguracao(
            f"Configuração inválida: {nome} deve ser 'true' ou 'false' (recebido: '{valor_bruto.strip()}')."
        )
    return valor == "true"


def carregar_configuracao() -> ConfiguracaoLLM:
    """Carrega e valida variáveis de ambiente e configura a política SSL."""
    load_dotenv()

    host = os.getenv("OLLAMA_HOST", "").strip().rstrip("/")
    if not host:
        raise ErroConfiguracao(
            "Configuração ausente: defina OLLAMA_HOST no arquivo .env "
            "(consulte o modelo em .env.example)."
        )

    parsed = urlparse(host)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ErroConfiguracao(
            "Configuração inválida: OLLAMA_HOST deve ser uma URL HTTP ou HTTPS válida "
            "(ex.: http://localhost:11434)."
        )

    model = os.getenv("OLLAMA_MODEL", "").strip()
    if not model:
        raise ErroConfiguracao(
            "Configuração ausente: defina OLLAMA_MODEL no arquivo .env "
            "(ex.: qwen3.5:9b-q4_K_M)."
        )

    verify_ssl = _ler_booleano_env("LLM_VERIFY_SSL", "true")
    require_auth = _ler_booleano_env("LLM_REQUIRE_AUTH", "false")
    api_key = os.getenv("LLM_API_KEY", "").strip()

    if require_auth and not api_key:
        raise ErroAutenticacao(
            "Credencial obrigatória ausente. Configure LLM_API_KEY no arquivo .env."
        )

    # Suprime avisos apenas quando o servidor usa certificado SSL autogerado.
    if not verify_ssl:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    return ConfiguracaoLLM(
        host=host,
        model=model,
        verify_ssl=verify_ssl,
        api_key=api_key,
        require_auth=require_auth,
    )


def capturar_entrada() -> str:
    """Captura um trecho jurídico multilinha informado pelo usuário."""
    if sys.stdin.isatty():
        print("=== Tradutor de Juridiquês (Versão Intermediária) ===")
        print(
            "Cole o trecho ou cláusula do contrato abaixo "
            "(pressione Enter em uma linha vazia para enviar):\n"
        )

    linhas = []
    while True:
        try:
            linha = input()
        except EOFError:
            break
        if linha == "":
            break
        linhas.append(linha)

    texto_juridico = "\n".join(linhas)
    if not texto_juridico.strip():
        raise ErroEntrada(
            "Entrada vazia: cole uma cláusula ou trecho contratual antes de enviar."
        )
    return texto_juridico


def preparar_solicitacao(
    config: ConfiguracaoLLM, texto_juridico: str
) -> tuple[str, dict[str, str], dict[str, Any]]:
    """Monta URL, cabeçalhos HTTP e payload JSON para a API REST do Ollama."""
    url = f"{config.host}/api/chat"
    headers = {"Content-Type": "application/json"}
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"

    payload = {
        "model": config.model,
        "messages": [
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": texto_juridico},
        ],
        "stream": False,
    }
    return url, headers, payload


def chamar_modelo(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    verify_ssl: bool,
) -> requests.Response:
    """Envia a requisição POST ao servidor Ollama tratando falhas de transporte."""
    try:
        return requests.post(
            url,
            headers=headers,
            json=payload,
            verify=verify_ssl,
            timeout=TIMEOUT_PADRAO_SEGUNDOS,
        )
    except requests.exceptions.Timeout as erro:
        raise ErroComunicacao(
            f"Tempo limite excedido ({TIMEOUT_PADRAO_SEGUNDOS}s) ao aguardar resposta do servidor LLM. "
            "O modelo pode estar em carregamento inicial; tente novamente em instantes."
        ) from erro
    except requests.exceptions.SSLError as erro:
        raise ErroComunicacao(
            "Falha na verificação do certificado SSL ao conectar ao servidor LLM. "
            "Se o servidor usar certificado autogerado, defina LLM_VERIFY_SSL=false no .env."
        ) from erro
    except requests.exceptions.ConnectionError as erro:
        raise ErroComunicacao(
            "Não foi possível conectar ao servidor LLM. Verifique se o serviço está ativo, "
            "se OLLAMA_HOST está correto e se a aplicação está na rede esperada (ex.: llm-network)."
        ) from erro
    except requests.exceptions.RequestException as erro:
        raise ErroComunicacao(
            "Falha de comunicação ao enviar a solicitação para o servidor LLM."
        ) from erro


def _extrair_erro_http(resposta: requests.Response) -> str:
    """Extrai mensagem textual segura do campo 'error' de uma resposta HTTP."""
    try:
        dados_erro = resposta.json()
    except ValueError:
        return ""

    if isinstance(dados_erro, dict):
        erro = dados_erro.get("error")
        if isinstance(erro, str):
            return erro.strip()
    return ""


def tratar_resposta(resposta: requests.Response, config: ConfiguracaoLLM) -> str:
    """Valida status HTTP e payload JSON da API e retorna o texto traduzido."""
    status = resposta.status_code
    if status >= 400:
        detalhe = _extrair_erro_http(resposta)
        if status in (401, 403):
            raise ErroAutenticacao(
                f"Falha de autenticação (HTTP {status}): credencial ausente, inválida ou sem "
                "permissão no servidor LLM. Verifique LLM_API_KEY."
            )
        if status == 404:
            detalhe_lower = detalhe.lower()
            if "model" in detalhe_lower and "not found" in detalhe_lower:
                raise ErroComunicacao(
                    f"Modelo '{config.model}' não encontrado no servidor Ollama ({detalhe}). "
                    "Confira a tag exata em OLLAMA_MODEL (ex.: qwen3.5:9b-q4_K_M)."
                )
            raise ErroComunicacao(
                f"Endpoint /api/chat não encontrado em '{config.host}' (HTTP 404). "
                "Verifique o valor de OLLAMA_HOST."
            )
        if status in (502, 503):
            raise ErroComunicacao(
                f"Serviço LLM temporariamente indisponível (HTTP {status}). "
                "No ambiente institucional, o servidor pode levar de 1 a 2 minutos após iniciar o container."
            )
        if status == 504:
            raise ErroComunicacao(
                "Gateway Timeout (HTTP 504): o servidor LLM demorou além do esperado para responder "
                "(comum no carregamento inicial do modelo). Tente novamente em instantes."
            )
        sufixo = f" ({detalhe})" if detalhe else ""
        raise ErroComunicacao(
            f"O servidor LLM retornou erro HTTP {status}{sufixo}."
        )

    try:
        dados = resposta.json()
    except ValueError as erro:
        raise ErroRespostaInvalida(
            "Resposta inválida do servidor LLM: o retorno não está em formato JSON válido."
        ) from erro

    if not isinstance(dados, dict) or not isinstance(dados.get("message"), dict):
        raise ErroRespostaInvalida(
            "Resposta inesperada do servidor LLM: campo 'message' ausente ou inválido."
        )

    conteudo = dados["message"].get("content")
    if not isinstance(conteudo, str):
        raise ErroRespostaInvalida(
            "Resposta inesperada do servidor LLM: campo 'message.content' ausente ou inválido."
        )

    linhas_limpas = []
    for linha in conteudo.splitlines():
        linha_limpa = linha.replace("**", "").strip()
        linha_limpa = re.sub(r"^[-*•]+\s*", "", linha_limpa).strip()
        if linha_limpa:
            linhas_limpas.append(linha_limpa)

    traducao = "\n".join(linhas_limpas)
    if not traducao:
        raise ErroRespostaInvalida(
            "O servidor LLM retornou uma resposta vazia. Tente novamente ou revise o trecho enviado."
        )
    return traducao


def apresentar_resultado(texto_juridico: str, traducao: str) -> None:
    """Exibe trecho analisado, resumo estruturado e aviso legal em card único."""
    prefixo = "\n" if sys.stdin.isatty() else ""
    borda_dupla = "=" * 64
    borda_simples = "-" * 64
    print(f"{prefixo}{borda_dupla}")
    print("  TRADUTOR DE JURIDIQUÊS — VERSÃO INTERMEDIÁRIA")
    print(borda_dupla)
    print("Trecho analisado:")
    print(texto_juridico.strip())
    print(borda_simples)
    print("Resumo simplificado:")
    for linha in traducao.splitlines():
        print(f"• {linha}")
    print(borda_simples)
    print(AVISO_LEGAL)
    print(borda_dupla)


def main() -> int:
    """Orquestra o fluxo principal da aplicação CLI."""
    prefixo = "\n" if sys.stdin.isatty() else ""
    try:
        config = carregar_configuracao()
        texto_juridico = capturar_entrada()
        url, headers, payload = preparar_solicitacao(config, texto_juridico)

        print(f"{prefixo}Traduzindo trecho...")
        resposta = chamar_modelo(url, headers, payload, config.verify_ssl)
        traducao = tratar_resposta(resposta, config)
        apresentar_resultado(texto_juridico, traducao)
        return 0
    except ErroAplicacao as erro:
        print(f"{prefixo}{erro}")
        return 1
    except KeyboardInterrupt:
        print(f"{prefixo}Operação cancelada pelo usuário.")
        return 130
    except Exception:
        print(
            f"{prefixo}Erro inesperado ao executar a aplicação. "
            "Verifique sua configuração e tente novamente."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
