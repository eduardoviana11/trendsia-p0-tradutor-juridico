"""Ponto de entrada da versão intermediária do Tradutor de Juridiquês."""

import sys

from src.cli import apresentar_resultado, capturar_entrada
from src.client import chamar_modelo, preparar_solicitacao, tratar_resposta
from src.config import carregar_configuracao
from src.exceptions import ErroAplicacao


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
