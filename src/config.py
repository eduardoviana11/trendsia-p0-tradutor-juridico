"""Carregamento e validação de configurações via variáveis de ambiente."""

from dataclasses import dataclass
import os
from urllib.parse import urlparse

from dotenv import load_dotenv
import urllib3

from src.exceptions import ErroAutenticacao, ErroConfiguracao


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
    valor = (
        padrao if valor_bruto is None or not valor_bruto.strip() else valor_bruto
    ).strip().lower()
    if valor not in ("true", "false"):
        raise ErroConfiguracao(
            f"Configuração inválida: {nome} deve ser 'true' ou 'false' "
            f"(recebido: '{valor_bruto.strip()}')."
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
