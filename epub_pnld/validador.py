"""Junta leitura e regras, e devolve o relatorio."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import regras
from .livro import EpubInvalido, abrir
from .modelo import ERRO, Ocorrencia


@dataclass
class Relatorio:
    arquivo: str
    ocorrencias: list[Ocorrencia] = field(default_factory=list)
    invalido: str = ""

    @property
    def erros(self) -> list[Ocorrencia]:
        return [o for o in self.ocorrencias if o.nivel == ERRO]

    @property
    def avisos(self) -> list[Ocorrencia]:
        return [o for o in self.ocorrencias if o.nivel != ERRO]

    @property
    def aprovado(self) -> bool:
        return not self.invalido and not self.erros

    def como_dicionario(self) -> dict:
        return {
            "arquivo": self.arquivo,
            "aprovado": self.aprovado,
            "invalido": self.invalido or None,
            "total_erros": len(self.erros),
            "total_avisos": len(self.avisos),
            "ocorrencias": [
                {
                    "codigo": o.codigo,
                    "nivel": o.nivel,
                    "mensagem": o.mensagem,
                    "arquivo": o.arquivo,
                    "linha": o.linha,
                }
                for o in self.ocorrencias
            ],
        }


def validar(caminho: str) -> Relatorio:
    """Aplica todas as regras a um .epub.

    Uma regra que estoura nao derruba as outras: o relatorio parcial de nove
    regras vale mais do que nenhum relatorio. O estouro vira ocorrencia com
    codigo proprio, para nao passar despercebido.
    """
    try:
        livro = abrir(caminho)
    except EpubInvalido as erro:
        return Relatorio(arquivo=caminho, invalido=str(erro))

    achados: list[Ocorrencia] = []
    for regra in regras.TODAS:
        try:
            achados.extend(regra(livro))
        except Exception as erro:  # noqa: BLE001 - deliberado, ver docstring
            achados.append(
                Ocorrencia(
                    "R000",
                    ERRO,
                    "a regra " + regra.__name__ + " falhou: " + repr(erro),
                    arquivo=caminho,
                )
            )

    achados.sort(key=lambda o: (o.arquivo, o.linha or 0, o.codigo))
    return Relatorio(arquivo=caminho, ocorrencias=achados)
