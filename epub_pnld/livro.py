"""Leitura do pacote EPUB: abre o zip e acha o que as regras precisam."""

from __future__ import annotations

import posixpath
import zipfile
from dataclasses import dataclass, field
from xml.etree import ElementTree

from .modelo import Documento, varrer

NS = {
    "container": "urn:oasis:names:tc:opendocument:xmlns:container",
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
    "xhtml": "http://www.w3.org/1999/xhtml",
}

XHTML = {"application/xhtml+xml"}


class EpubInvalido(Exception):
    """O arquivo nem chega a ser um EPUB — nao adianta aplicar regra."""


@dataclass
class Livro:
    caminho: str
    nomes_no_zip: list[str]
    primeiro_no_zip: str
    mimetype_comprimido: bool
    mimetype_conteudo: bytes
    opf_caminho: str
    opf: ElementTree.Element
    documentos: list[Documento] = field(default_factory=list)
    nav: Documento | None = None

    # --- atalhos que mais de uma regra usa ---

    def metadados(self, termo: str) -> list[str]:
        """Valores de um termo Dublin Core, ex. 'title', 'language'."""
        achados = self.opf.findall(f".//dc:{termo}", NS)
        return [(e.text or "").strip() for e in achados if (e.text or "").strip()]

    def propriedades(self) -> dict[str, list[str]]:
        """Os <meta property="..."> do OPF3, que e onde vive a acessibilidade."""
        saida: dict[str, list[str]] = {}
        for e in self.opf.findall(".//opf:meta", NS) + self.opf.findall(".//meta"):
            prop = (e.get("property") or "").strip()
            valor = (e.text or "").strip()
            if prop:
                saida.setdefault(prop, []).append(valor)
        return saida

    def idioma(self) -> str:
        valores = self.metadados("language")
        return valores[0] if valores else ""


def _ler(zf: zipfile.ZipFile, nome: str) -> bytes:
    try:
        return zf.read(nome)
    except KeyError:
        return b""


def abrir(caminho: str) -> Livro:
    """Abre o .epub e devolve o que as regras consomem.

    So levanta `EpubInvalido` quando nao ha o que validar: zip quebrado,
    container ausente ou OPF ilegivel. Tudo o mais vira OCORRENCIA, porque o
    proposito da ferramenta e listar problema, nao parar no primeiro.
    """
    try:
        zf = zipfile.ZipFile(caminho)
    except (zipfile.BadZipFile, FileNotFoundError, OSError) as erro:
        raise EpubInvalido(f"nao foi possivel abrir como zip: {erro}") from erro

    with zf:
        infos = zf.infolist()
        if not infos:
            raise EpubInvalido("o pacote esta vazio")
        nomes = [i.filename for i in infos]

        info_mime = next((i for i in infos if i.filename == "mimetype"), None)
        container = _ler(zf, "META-INF/container.xml")
        if not container:
            raise EpubInvalido("falta META-INF/container.xml")
        try:
            raiz = ElementTree.fromstring(container)
        except ElementTree.ParseError as erro:
            raise EpubInvalido(f"META-INF/container.xml ilegivel: {erro}") from erro

        rootfile = raiz.find(".//container:rootfile", NS)
        opf_caminho = (rootfile.get("full-path") if rootfile is not None else "") or ""
        if not opf_caminho:
            raise EpubInvalido("container.xml nao aponta para nenhum OPF")

        bruto_opf = _ler(zf, opf_caminho)
        if not bruto_opf:
            raise EpubInvalido(f"o OPF declarado nao existe no pacote: {opf_caminho}")
        try:
            opf = ElementTree.fromstring(bruto_opf)
        except ElementTree.ParseError as erro:
            raise EpubInvalido(f"OPF ilegivel: {erro}") from erro

        base = posixpath.dirname(opf_caminho)
        documentos: list[Documento] = []
        nav: Documento | None = None

        for item in opf.findall(".//opf:manifest/opf:item", NS):
            tipo = (item.get("media-type") or "").strip()
            href = (item.get("href") or "").strip()
            if not href or tipo not in XHTML:
                continue
            alvo = posixpath.normpath(posixpath.join(base, href)) if base else href
            conteudo = _ler(zf, alvo)
            if not conteudo:
                continue
            doc = varrer(alvo, conteudo)
            documentos.append(doc)
            if "nav" in (item.get("properties") or "").split():
                nav = doc

        return Livro(
            caminho=caminho,
            nomes_no_zip=nomes,
            primeiro_no_zip=nomes[0],
            mimetype_comprimido=bool(info_mime and info_mime.compress_type != zipfile.ZIP_STORED),
            mimetype_conteudo=_ler(zf, "mimetype"),
            opf_caminho=opf_caminho,
            opf=opf,
            documentos=documentos,
            nav=nav,
        )
