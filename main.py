"""Versão intermediária do Tradutor de Juridiquês via CLI integrado ao Ollama."""

from dataclasses import dataclass
import os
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
    "1. Resuma a explicação em no máximo 3 linhas curtas e diretas.\n"
    "2. Explique na prática direitos, deveres, cobranças, prazos, multas ou "
    "riscos presentes no texto.\n"
    "3. Não invente informações, valores ou cláusulas que não estejam no "
    "trecho fornecido.\n"
    "4. Responda sem jargão jurídico e sem formatação excessiva."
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
    """Captura um trecho jurídico multilinha informado pelo usuário no terminal."""
    print("=== Tradutor de Juridiquês (Versão Intermediária) ===")
    print("Cole o trecho ou cláusula do contrato abaixo.")
    print("Pressione Enter em uma linha vazia para enviar:\n")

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
    """Envia a requisição POST ao servidor Ollama e retorna a resposta HTTP."""
    return requests.post(
        url,
        headers=headers,
        json=payload,
        verify=verify_ssl,
        timeout=TIMEOUT_PADRAO_SEGUNDOS,
    )


def tratar_resposta(resposta: requests.Response) -> str:
    """Valida o retorno da API e extrai o texto traduzido pelo modelo."""
    resposta.raise_for_status()
    dados = resposta.json()
    return dados["message"]["content"].strip()


def apresentar_resultado(traducao: str) -> None:
    """Exibe a tradução simplificada acompanhada do aviso legal obrigatório."""
    print("\n--- Tradução Simplificada ---")
    print(traducao)
    print(f"\n{AVISO_LEGAL}")


def main() -> int:
    """Orquestra o fluxo principal da aplicação CLI."""
    try:
        config = carregar_configuracao()
        texto_juridico = capturar_entrada()
        url, headers, payload = preparar_solicitacao(config, texto_juridico)

        print("\nTraduzindo trecho...")
        resposta = chamar_modelo(url, headers, payload, config.verify_ssl)
        traducao = tratar_resposta(resposta)
        apresentar_resultado(traducao)
        return 0
    except ErroAplicacao as erro:
        print(f"\n{erro}")
        return 1
    except KeyboardInterrupt:
        print("\nOperação cancelada pelo usuário.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
