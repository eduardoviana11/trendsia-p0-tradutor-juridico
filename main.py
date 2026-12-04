"""Versão intermediária do Tradutor de Juridiquês via CLI integrado ao Ollama."""

from dataclasses import dataclass
import os
from typing import Any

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


@dataclass(frozen=True)
class ConfiguracaoLLM:
    """Agrupa as configurações necessárias para acessar o servidor LLM."""

    host: str
    model: str
    verify_ssl: bool
    api_key: str
    require_auth: bool


def carregar_configuracao() -> ConfiguracaoLLM:
    """Carrega variáveis de ambiente e configura a política de verificação SSL."""
    load_dotenv()

    host = os.getenv("OLLAMA_HOST", "http://localhost:11434").strip().rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "qwen3.5:9b-q4_K_M").strip()
    verify_ssl = os.getenv("LLM_VERIFY_SSL", "true").strip().lower() == "true"
    require_auth = os.getenv("LLM_REQUIRE_AUTH", "false").strip().lower() == "true"
    api_key = os.getenv("LLM_API_KEY", "").strip()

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

    return "\n".join(linhas)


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
    config = carregar_configuracao()
    texto_juridico = capturar_entrada()
    url, headers, payload = preparar_solicitacao(config, texto_juridico)

    print("\nTraduzindo trecho...")
    resposta = chamar_modelo(url, headers, payload, config.verify_ssl)
    traducao = tratar_resposta(resposta)
    apresentar_resultado(traducao)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
