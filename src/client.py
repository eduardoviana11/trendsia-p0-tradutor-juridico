"""Integração REST com o Ollama: montagem de payload, chamada e tratamento."""

import re
from typing import Any

import requests

from src.config import ConfiguracaoLLM
from src.exceptions import ErroAutenticacao, ErroComunicacao, ErroRespostaInvalida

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

TIMEOUT_PADRAO_SEGUNDOS = 180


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
        raise ErroComunicacao(f"O servidor LLM retornou erro HTTP {status}{sufixo}.")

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
