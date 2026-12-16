"""Estruturas de dados compartilhadas pelas regras."""

from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser

ERRO = "erro"
AVISO = "aviso"


@dataclass(frozen=True)
class Ocorrencia:
    """Uma nao conformidade encontrada.

    `codigo` e estavel: e por ele que um relatorio antigo se compara a um novo
    depois da correcao, entao ele nunca muda de significado.
    """

    codigo: str
    nivel: str
    mensagem: str
    arquivo: str = ""
    linha: int | None = None

    def como_linha(self) -> str:
        onde = self.arquivo
        if self.linha is not None:
            onde = f"{onde}:{self.linha}"
        prefixo = f"{self.codigo} {self.nivel.upper()}"
        return f"{prefixo} | {onde} | {self.mensagem}" if onde else f"{prefixo} | {self.mensagem}"


@dataclass
class Documento:
    """Um documento de conteudo do EPUB, ja lido e varrido."""

    caminho: str
    tags: list[tuple[str, dict[str, str], int]] = field(default_factory=list)
    texto_de_link: dict[int, str] = field(default_factory=dict)

    def de_nome(self, *nomes: str):
        alvo = {n.lower() for n in nomes}
        return [t for t in self.tags if t[0] in alvo]


class _Varredor(HTMLParser):
    """Varre XHTML guardando tag, atributos e LINHA.

    A linha e o que torna o relatorio acionavel: sem ela o revisor recebe
    "falta alt em alguma imagem" e tem de procurar no arquivo inteiro.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str], int]] = []
        self.texto_de_link: dict[int, str] = {}
        self._links_abertos: list[int] = []

    def handle_starttag(self, tag, attrs):
        linha = self.getpos()[0]
        self.tags.append((tag.lower(), {k.lower(): (v or "") for k, v in attrs}, linha))
        if tag.lower() == "a":
            self._links_abertos.append(linha)
            self.texto_de_link.setdefault(linha, "")

    def handle_startendtag(self, tag, attrs):
        linha = self.getpos()[0]
        self.tags.append((tag.lower(), {k.lower(): (v or "") for k, v in attrs}, linha))

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._links_abertos:
            self._links_abertos.pop()

    def handle_data(self, data):
        if self._links_abertos and data.strip():
            linha = self._links_abertos[-1]
            self.texto_de_link[linha] = (self.texto_de_link.get(linha, "") + " " + data.strip()).strip()


def varrer(caminho: str, conteudo: bytes) -> Documento:
    varredor = _Varredor()
    try:
        varredor.feed(conteudo.decode("utf-8", errors="replace"))
    except Exception:  # documento quebrado nao derruba a validacao inteira
        pass
    return Documento(caminho=caminho, tags=varredor.tags, texto_de_link=varredor.texto_de_link)
