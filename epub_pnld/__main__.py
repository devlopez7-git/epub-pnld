"""Linha de comando: python -m epub_pnld obra.epub"""

from __future__ import annotations

import argparse
import json
import sys

from .validador import Relatorio, validar

# 0 aprovado, 1 reprovado, 2 nem e um EPUB. Separados de proposito: no CI, "o
# arquivo chegou corrompido" nao e a mesma falha que "a obra tem problema".
SAIDA_OK = 0
SAIDA_REPROVADO = 1
SAIDA_INVALIDO = 2


def _texto(rel: Relatorio) -> str:
    linhas = [rel.arquivo]
    if rel.invalido:
        linhas.append("  NAO E UM EPUB VALIDO: " + rel.invalido)
        return "\n".join(linhas)
    for o in rel.ocorrencias:
        linhas.append("  " + o.como_linha())
    veredito = "APROVADO" if rel.aprovado else "REPROVADO"
    linhas.append(
        "  -> "
        + veredito
        + ": "
        + str(len(rel.erros))
        + " erro(s), "
        + str(len(rel.avisos))
        + " aviso(s)"
    )
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(
        prog="epub-pnld",
        description="Confere a acessibilidade de um EPUB 3 contra o que o edital do PNLD e a WCAG cobram.",
    )
    cli.add_argument("arquivos", nargs="+", help="um ou mais .epub")
    cli.add_argument("--json", action="store_true", help="saida em JSON, para CI")
    cli.add_argument(
        "--so-erros",
        action="store_true",
        help="omite os avisos e lista apenas o que reprova",
    )
    args = cli.parse_args(argv)

    relatorios = [validar(caminho) for caminho in args.arquivos]
    if args.so_erros:
        for rel in relatorios:
            rel.ocorrencias = rel.erros

    if args.json:
        print(json.dumps([r.como_dicionario() for r in relatorios], ensure_ascii=False, indent=2))
    else:
        print("\n".join(_texto(r) for r in relatorios))

    if any(r.invalido for r in relatorios):
        return SAIDA_INVALIDO
    return SAIDA_OK if all(r.aprovado for r in relatorios) else SAIDA_REPROVADO


if __name__ == "__main__":
    sys.exit(main())
