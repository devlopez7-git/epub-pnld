"""As regras, uma funcao cada.

Cada funcao recebe o `Livro` e devolve as ocorrencias que achou. Regra nova e
uma funcao nova e uma entrada em TODAS — e so. O codigo (R001...) e estavel,
porque e por ele que um relatorio antigo se compara a um novo depois da
correcao.

A divisao entre ERRO e AVISO nao e estetica: ERRO e o que reprova na avaliacao
ou quebra leitor de tela; AVISO e o que precisa de olho humano e nao da para
decidir por automacao.
"""

from __future__ import annotations

from .livro import Livro
from .modelo import AVISO, ERRO, Ocorrencia

# EPUB Accessibility 1.1: os metadados que o edital cobra no pacote.
METADADOS_DE_ACESSIBILIDADE = (
    "schema:accessMode",
    "schema:accessibilityFeature",
    "schema:accessibilityHazard",
    "schema:accessibilitySummary",
    "schema:accessModeSufficient",
)

CABECALHOS = ("h1", "h2", "h3", "h4", "h5", "h6")


def mimetype_no_lugar(livro: Livro) -> list[Ocorrencia]:
    """R001 - o mimetype precisa ser o primeiro item e ficar SEM compressao.

    E a unica regra do EPUB que nao e sobre conteudo e sim sobre o zip: o leitor
    identifica o formato lendo os primeiros bytes do arquivo, antes de abrir o
    indice. Comprimido, alguns leitores recusam o pacote inteiro.
    """
    achados = []
    if livro.mimetype_conteudo.strip() != b"application/epub+zip":
        achados.append(
            Ocorrencia(
                "R001",
                ERRO,
                "o arquivo mimetype nao contem exatamente application/epub+zip",
                arquivo="mimetype",
            )
        )
    if livro.primeiro_no_zip != "mimetype":
        achados.append(
            Ocorrencia(
                "R001",
                ERRO,
                "mimetype precisa ser o primeiro item do pacote; hoje o primeiro e "
                + livro.primeiro_no_zip,
                arquivo="mimetype",
            )
        )
    if livro.mimetype_comprimido:
        achados.append(
            Ocorrencia(
                "R001",
                ERRO,
                "mimetype esta comprimido e precisa ser armazenado sem compressao",
                arquivo="mimetype",
            )
        )
    return achados


def metadados_obrigatorios(livro: Livro) -> list[Ocorrencia]:
    """R002 - titulo, idioma e identificador no OPF."""
    achados = []
    for termo, rotulo in (
        ("title", "titulo"),
        ("language", "idioma"),
        ("identifier", "identificador"),
    ):
        if not livro.metadados(termo):
            achados.append(
                Ocorrencia(
                    "R002",
                    ERRO,
                    "falta o " + rotulo + " (dc:" + termo + ") nos metadados",
                    arquivo=livro.opf_caminho,
                )
            )
    return achados


def metadados_de_acessibilidade(livro: Livro) -> list[Ocorrencia]:
    """R003 - os cinco metadados de acessibilidade da EPUB Accessibility 1.1.

    Sao o que permite a uma biblioteca ou ao avaliador saber se a obra atende
    sem abrir o arquivo. Ausentes, a obra pode ate ser acessivel e nao ser
    reconhecida como tal.
    """
    presentes = livro.propriedades()
    achados = []
    for prop in METADADOS_DE_ACESSIBILIDADE:
        if not any(presentes.get(prop, [])):
            achados.append(
                Ocorrencia(
                    "R003",
                    ERRO,
                    "falta o metadado de acessibilidade " + prop,
                    arquivo=livro.opf_caminho,
                )
            )
    return achados


def idioma_nos_documentos(livro: Livro) -> list[Ocorrencia]:
    """R004 - cada documento declara idioma em lang e xml:lang.

    Sem isso o leitor de tela pronuncia portugues com fonetica de ingles, que e
    a falha de acessibilidade mais audivel que existe.
    """
    achados = []
    for doc in livro.documentos:
        htmls = doc.de_nome("html")
        if not htmls:
            continue
        _, attrs, linha = htmls[0]
        if not attrs.get("lang", "").strip():
            achados.append(
                Ocorrencia(
                    "R004",
                    ERRO,
                    "o elemento html nao declara lang",
                    arquivo=doc.caminho,
                    linha=linha,
                )
            )
        if not attrs.get("xml:lang", "").strip():
            achados.append(
                Ocorrencia(
                    "R004",
                    ERRO,
                    "o elemento html nao declara xml:lang",
                    arquivo=doc.caminho,
                    linha=linha,
                )
            )
    return achados


def idioma_coerente(livro: Livro) -> list[Ocorrencia]:
    """R005 - o idioma do documento bate com o declarado no OPF."""
    do_opf = livro.idioma().lower()
    if not do_opf:
        return []
    achados = []
    for doc in livro.documentos:
        htmls = doc.de_nome("html")
        if not htmls:
            continue
        _, attrs, linha = htmls[0]
        do_doc = attrs.get("lang", "").strip().lower()
        if do_doc and do_doc.split("-")[0] != do_opf.split("-")[0]:
            achados.append(
                Ocorrencia(
                    "R005",
                    AVISO,
                    "o documento declara " + do_doc + " e o pacote declara " + do_opf,
                    arquivo=doc.caminho,
                    linha=linha,
                )
            )
    return achados


def imagens_com_alternativa(livro: Livro) -> list[Ocorrencia]:
    """R006 - toda imagem precisa de alt.

    Um alt vazio e valido e significa decorativa: a imagem e ignorada pelo
    leitor de tela de proposito. O que reprova e o atributo AUSENTE, porque ai o
    leitor anuncia o nome do arquivo.
    """
    achados = []
    for doc in livro.documentos:
        for _, attrs, linha in doc.de_nome("img"):
            if "alt" not in attrs:
                origem = attrs.get("src", "sem src")
                achados.append(
                    Ocorrencia(
                        "R006",
                        ERRO,
                        "imagem sem atributo alt; src: " + origem,
                        arquivo=doc.caminho,
                        linha=linha,
                    )
                )
    return achados


def hierarquia_de_cabecalhos(livro: Livro) -> list[Ocorrencia]:
    """R007 - os titulos nao pulam nivel.

    Pular de h2 para h4 quebra a navegacao por cabecalho, que e como quem usa
    leitor de tela percorre o capitulo.
    """
    achados = []
    for doc in livro.documentos:
        anterior = 0
        for nome, _, linha in doc.tags:
            if nome not in CABECALHOS:
                continue
            nivel = int(nome[1])
            if anterior and nivel > anterior + 1:
                achados.append(
                    Ocorrencia(
                        "R007",
                        ERRO,
                        nome + " vem depois de h" + str(anterior) + " e pula nivel",
                        arquivo=doc.caminho,
                        linha=linha,
                    )
                )
            anterior = nivel
    return achados


def tabelas_com_cabecalho(livro: Livro) -> list[Ocorrencia]:
    """R008 - tabela de dados precisa de th.

    Sem celula de cabecalho o leitor de tela le a tabela como texto corrido e a
    relacao entre dado e coluna se perde. Fica como AVISO porque tabela usada
    so para diagramar nao tem cabecalho mesmo.
    """
    achados = []
    for doc in livro.documentos:
        tabelas = doc.de_nome("table")
        if not tabelas:
            continue
        if not doc.de_nome("th"):
            _, _, linha = tabelas[0]
            achados.append(
                Ocorrencia(
                    "R008",
                    AVISO,
                    "ha tabela no documento e nenhuma celula th; se for tabela de "
                    "dados, falta cabecalho",
                    arquivo=doc.caminho,
                    linha=linha,
                )
            )
    return achados


def sumario_navegavel(livro: Livro) -> list[Ocorrencia]:
    """R009 - existe documento de navegacao e ele tem sumario."""
    if livro.nav is None:
        return [
            Ocorrencia(
                "R009",
                ERRO,
                "o manifesto nao declara nenhum item com properties=nav",
                arquivo=livro.opf_caminho,
            )
        ]
    tipos = {attrs.get("epub:type", "") for _, attrs, _ in livro.nav.de_nome("nav")}
    if not any("toc" in t.split() for t in tipos):
        return [
            Ocorrencia(
                "R009",
                ERRO,
                "o documento de navegacao nao tem nav com epub:type=toc",
                arquivo=livro.nav.caminho,
            )
        ]
    return []


def links_com_texto(livro: Livro) -> list[Ocorrencia]:
    """R010 - link precisa de texto, aria-label ou title.

    Link vazio e anunciado so como "link". A imagem dentro dele conta, desde que
    ela tenha alt preenchido.
    """
    achados = []
    for doc in livro.documentos:
        for _, attrs, linha in doc.de_nome("a"):
            if not attrs.get("href", "").strip():
                continue
            tem_texto = bool(doc.texto_de_link.get(linha, "").strip())
            tem_rotulo = bool(
                attrs.get("aria-label", "").strip() or attrs.get("title", "").strip()
            )
            if tem_texto or tem_rotulo:
                continue
            imagem_descrita = any(
                a.get("alt", "").strip()
                for n, a, l in doc.tags
                if n == "img" and l == linha
            )
            if not imagem_descrita:
                achados.append(
                    Ocorrencia(
                        "R010",
                        ERRO,
                        "link sem texto, aria-label ou title",
                        arquivo=doc.caminho,
                        linha=linha,
                    )
                )
    return achados


TODAS = (
    mimetype_no_lugar,
    metadados_obrigatorios,
    metadados_de_acessibilidade,
    idioma_nos_documentos,
    idioma_coerente,
    imagens_com_alternativa,
    hierarquia_de_cabecalhos,
    tabelas_com_cabecalho,
    sumario_navegavel,
    links_com_texto,
)
