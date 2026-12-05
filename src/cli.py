"""Entrada e apresentação de resultados na interface de linha de comando."""

import sys

from src.exceptions import ErroEntrada

AVISO_LEGAL = (
    "Aviso: Esta tradução tem caráter meramente informacional e preliminar "
    "e não substitui orientação jurídica profissional."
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
