# epub-pnld

Confere a **acessibilidade de um EPUB 3** contra o que o edital do PNLD e as
normas da W3C/WCAG cobram, e devolve um relatório com **arquivo e linha** de
cada não conformidade.

Nasceu de um trabalho repetido: antes de mandar a obra para avaliação, alguém
abria arquivo por arquivo procurando imagem sem `alt`, título que pula nível e
metadado de acessibilidade faltando no pacote. É conferência mecânica, e
conferência mecânica erra quando o volume cresce.

**Sem dependência nenhuma** — só a biblioteca padrão do Python. Birô editorial
roda em máquina que não tem permissão para instalar pacote, e uma ferramenta de
conferência que exige `pip install` de terceiros não entra no fluxo.

## Uso

```bash
python -m epub_pnld obra.epub
```

```
obra.epub
  R004 ERRO | OEBPS/cap1.xhtml:2 | o elemento html nao declara lang
  R007 ERRO | OEBPS/cap1.xhtml:6 | h3 vem depois de h1 e pula nivel
  R006 ERRO | OEBPS/cap1.xhtml:7 | imagem sem atributo alt; src: fig1.png
  R008 AVISO | OEBPS/cap1.xhtml:8 | ha tabela no documento e nenhuma celula th
  R003 ERRO | OEBPS/pacote.opf | falta o metadado de acessibilidade schema:accessMode
  -> REPROVADO: 13 erro(s), 1 aviso(s)
```

Várias obras de uma vez, e saída para automação:

```bash
python -m epub_pnld entrega/*.epub --json
python -m epub_pnld obra.epub --so-erros
```

### Código de saída

| Código | Significado |
|---|---|
| `0` | aprovado |
| `1` | reprovado — há erro a corrigir |
| `2` | o arquivo nem é um EPUB legível |

O `2` é separado do `1` de propósito: num pipeline, *"a obra tem problema"* e
*"o arquivo chegou corrompido"* pedem providências diferentes, e juntar os dois
num código só obriga a ler o log para saber qual aconteceu.

## As regras

| Código | O que confere | Nível |
|---|---|---|
| **R001** | `mimetype` é o primeiro item do pacote e está sem compressão | erro |
| **R002** | `dc:title`, `dc:language` e `dc:identifier` no OPF | erro |
| **R003** | os cinco metadados da EPUB Accessibility 1.1 (`accessMode`, `accessModeSufficient`, `accessibilityFeature`, `accessibilityHazard`, `accessibilitySummary`) | erro |
| **R004** | cada documento declara `lang` **e** `xml:lang` | erro |
| **R005** | o idioma do documento bate com o do pacote | aviso |
| **R006** | toda `<img>` tem atributo `alt` | erro |
| **R007** | os cabeçalhos não pulam nível | erro |
| **R008** | tabela tem célula `<th>` | aviso |
| **R009** | existe documento de navegação com `<nav epub:type="toc">` | erro |
| **R010** | link tem texto, `aria-label` ou `title` | erro |

### Por que erro e aviso são coisas diferentes

**Erro** é o que reprova na avaliação ou quebra leitor de tela. **Aviso** é o
que precisa de olho humano e nenhuma automação decide sozinha — tabela usada só
para diagramar não tem cabeçalho mesmo, e marcar isso como erro treinaria o
revisor a ignorar o relatório.

Duas decisões que parecem detalhe e não são:

- **`alt=""` não é erro.** Alt vazio é válido e significa *decorativa*: o leitor
  de tela pula a imagem de propósito. O que reprova é o atributo **ausente**,
  porque aí o leitor anuncia o nome do arquivo. Uma ferramenta que exige
  descrição em toda imagem faz o revisor escrever texto alternativo para
  filete de borda.
- **A linha vem junto.** Sem ela o relatório diz "falta `alt` em alguma imagem"
  e quem corrige procura no arquivo inteiro. Por isso a varredura é feita com
  `HTMLParser`, que entrega posição, em vez de um `ElementTree`, que não.

## Como a validação é organizada

```
epub_pnld/modelo.py      Ocorrencia + a varredura de XHTML com linha
epub_pnld/livro.py       abre o zip, acha o OPF e os documentos de conteudo
epub_pnld/regras.py      as 10 regras, uma funcao cada
epub_pnld/validador.py   aplica todas e monta o relatorio
epub_pnld/__main__.py    a linha de comando
```

**Regra nova é uma função nova** em `regras.py` e uma entrada em `TODAS`. A
função recebe o `Livro` e devolve as ocorrências que achou — não precisa saber
nada sobre zip, sobre as outras regras nem sobre como o relatório é impresso.

Duas garantias que vêm dessa separação:

1. **Uma regra que estoura não derruba as outras.** O erro vira uma ocorrência
   de código `R000`, e o relatório das outras nove sai. Relatório parcial vale
   mais que nenhum relatório, mas a falha não pode passar calada.
2. **O código da regra é estável.** `R006` significa a mesma coisa hoje e daqui
   a um ano, então um relatório antigo se compara com um novo depois da
   correção. É isso que permite medir se a obra melhorou.

## Testes

```bash
python -m unittest discover -s tests -t tests -v
```

18 testes, sem dependência. Os EPUBs de teste são **montados em memória pelo
próprio teste**, não comitados como arquivo: um `.epub` no repositório é um
binário opaco que ninguém revisa, enquanto o XHTML escrito em `tests/apoio.py`
deixa visível qual defeito está sendo exercitado.

A suíte cobre os três caminhos que importam: obra conforme passa limpa, obra
com defeito acusa cada código esperado, e arquivo que não é EPUB sai com o
código 2 em vez de estourar.

## Limites conhecidos

Isto **não substitui** o EPUBCheck nem o Ace da DAISY — ele não valida o schema
do EPUB nem calcula contraste de cor. Ele cobre a camada que esses dois deixam
passar ou reportam de forma difícil de acionar: a conformidade que o **edital**
cobra, em português, com arquivo e linha.

Três coisas que ele ainda não faz e que não estão escondidas:

- não verifica se o texto alternativo **descreve** a imagem, só se existe
- não lê EPUB com `.epub` criptografado (DRM)
- não valida MathML nem mídia sincronizada (Media Overlays)

## Licença

MIT — veja [LICENSE](LICENSE).
