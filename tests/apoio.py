"""Monta EPUBs de mentira em disco temporario, para os testes.

Fixture em arquivo seria um binario opaco no repositorio: ninguem revisa um
.epub comitado. Montar aqui deixa visivel, no proprio teste, QUAL defeito esta
sendo exercitado.
"""

from __future__ import annotations

import zipfile

CONTAINER = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/pacote.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""

OPF_BOM = """<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>Obra de teste</dc:title>
    <dc:language>pt-BR</dc:language>
    <dc:identifier id="pub-id">urn:uuid:0000</dc:identifier>
    <meta property="schema:accessMode">textual</meta>
    <meta property="schema:accessModeSufficient">textual</meta>
    <meta property="schema:accessibilityFeature">structuralNavigation</meta>
    <meta property="schema:accessibilityHazard">none</meta>
    <meta property="schema:accessibilitySummary">Obra com navegacao estrutural e texto alternativo.</meta>
  </metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    <item id="cap1" href="cap1.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine><itemref idref="cap1"/></spine>
</package>
"""

OPF_RUIM = """<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>Obra sem nada</dc:title>
  </metadata>
  <manifest>
    <item id="cap1" href="cap1.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine><itemref idref="cap1"/></spine>
</package>
"""

NAV_BOM = """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="pt-BR" xml:lang="pt-BR">
<head><title>Sumario</title></head>
<body>
  <nav epub:type="toc"><ol><li><a href="cap1.xhtml">Capitulo 1</a></li></ol></nav>
</body>
</html>
"""

CAP_BOM = """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" lang="pt-BR" xml:lang="pt-BR">
<head><title>Capitulo 1</title></head>
<body>
  <h1>Capitulo 1</h1>
  <h2>Secao</h2>
  <p><img src="fig1.png" alt="Grafico da producao anual"/></p>
  <p><img src="borda.png" alt=""/></p>
  <table><tr><th>Ano</th></tr><tr><td>2026</td></tr></table>
  <p><a href="cap1.xhtml">voltar ao inicio</a></p>
</body>
</html>
"""

CAP_RUIM = """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml">
<head><title>Capitulo 1</title></head>
<body>
  <h1>Capitulo 1</h1>
  <h3>Pulou o h2</h3>
  <p><img src="fig1.png"/></p>
  <table><tr><td>2026</td></tr></table>
  <p><a href="cap1.xhtml"></a></p>
</body>
</html>
"""


def montar(destino, itens, mimetype_primeiro=True, comprimir_mimetype=False):
    """Escreve um .epub em `destino` a partir de um dicionario nome -> texto."""
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as zf:
        if mimetype_primeiro:
            zf.writestr(
                zipfile.ZipInfo("mimetype"),
                "application/epub+zip",
                compress_type=zipfile.ZIP_DEFLATED if comprimir_mimetype else zipfile.ZIP_STORED,
            )
        for nome, texto in itens.items():
            zf.writestr(nome, texto)
        if not mimetype_primeiro:
            zf.writestr(
                zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED
            )
    return destino


def conforme(destino):
    return montar(
        destino,
        {
            "META-INF/container.xml": CONTAINER,
            "OEBPS/pacote.opf": OPF_BOM,
            "OEBPS/nav.xhtml": NAV_BOM,
            "OEBPS/cap1.xhtml": CAP_BOM,
        },
    )


def com_defeitos(destino):
    return montar(
        destino,
        {
            "META-INF/container.xml": CONTAINER,
            "OEBPS/pacote.opf": OPF_RUIM,
            "OEBPS/cap1.xhtml": CAP_RUIM,
        },
    )
