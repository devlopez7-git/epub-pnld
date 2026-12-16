import json
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import apoio  # noqa: E402  (fica ao lado deste arquivo)

from epub_pnld import validar  # noqa: E402
from epub_pnld.__main__ import main  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)

    def caminho(self, nome):
        return os.path.join(self.pasta.name, nome)

    def codigos(self, relatorio):
        return {o.codigo for o in relatorio.ocorrencias}


class ObraConforme(Base):
    def test_obra_conforme_passa_limpa(self):
        rel = validar(apoio.conforme(self.caminho("boa.epub")))
        self.assertEqual(rel.invalido, "")
        self.assertTrue(rel.aprovado, [o.como_linha() for o in rel.ocorrencias])
        self.assertEqual(rel.ocorrencias, [])

    def test_alt_vazio_conta_como_decorativa(self):
        # A obra conforme tem um <img alt=""> de proposito: alt vazio e valido
        # e nao pode virar erro, senao a ferramenta obriga a descrever enfeite.
        rel = validar(apoio.conforme(self.caminho("boa.epub")))
        self.assertNotIn("R006", self.codigos(rel))


class ObraComDefeitos(Base):
    def setUp(self):
        super().setUp()
        self.rel = validar(apoio.com_defeitos(self.caminho("ruim.epub")))

    def test_acusa_metadados_faltando(self):
        self.assertIn("R002", self.codigos(self.rel))  # idioma e identificador
        self.assertIn("R003", self.codigos(self.rel))  # os cinco de acessibilidade

    def test_acusa_idioma_ausente_no_documento(self):
        self.assertIn("R004", self.codigos(self.rel))

    def test_acusa_imagem_sem_alt(self):
        self.assertIn("R006", self.codigos(self.rel))

    def test_acusa_salto_de_cabecalho(self):
        self.assertIn("R007", self.codigos(self.rel))
        salto = [o for o in self.rel.ocorrencias if o.codigo == "R007"][0]
        self.assertEqual(salto.linha, 6)  # a linha do <h3>, nao a do arquivo todo

    def test_acusa_tabela_sem_cabecalho_como_aviso(self):
        tabela = [o for o in self.rel.ocorrencias if o.codigo == "R008"]
        self.assertTrue(tabela)
        self.assertEqual(tabela[0].nivel, "aviso")

    def test_acusa_falta_de_sumario(self):
        self.assertIn("R009", self.codigos(self.rel))

    def test_acusa_link_vazio(self):
        self.assertIn("R010", self.codigos(self.rel))

    def test_reprova(self):
        self.assertFalse(self.rel.aprovado)
        self.assertTrue(self.rel.erros)


class Empacotamento(Base):
    def test_mimetype_fora_da_primeira_posicao(self):
        caminho = apoio.montar(
            self.caminho("ordem.epub"),
            {
                "META-INF/container.xml": apoio.CONTAINER,
                "OEBPS/pacote.opf": apoio.OPF_BOM,
                "OEBPS/nav.xhtml": apoio.NAV_BOM,
                "OEBPS/cap1.xhtml": apoio.CAP_BOM,
            },
            mimetype_primeiro=False,
        )
        rel = validar(caminho)
        self.assertIn("R001", self.codigos(rel))

    def test_mimetype_comprimido(self):
        caminho = apoio.montar(
            self.caminho("comprimido.epub"),
            {
                "META-INF/container.xml": apoio.CONTAINER,
                "OEBPS/pacote.opf": apoio.OPF_BOM,
                "OEBPS/nav.xhtml": apoio.NAV_BOM,
                "OEBPS/cap1.xhtml": apoio.CAP_BOM,
            },
            comprimir_mimetype=True,
        )
        rel = validar(caminho)
        self.assertIn("R001", self.codigos(rel))


class NaoEhEpub(Base):
    def test_arquivo_que_nao_e_zip(self):
        caminho = self.caminho("texto.epub")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write("isto nao e um epub")
        rel = validar(caminho)
        self.assertTrue(rel.invalido)
        self.assertFalse(rel.aprovado)

    def test_zip_sem_container(self):
        caminho = self.caminho("sem-container.epub")
        with zipfile.ZipFile(caminho, "w") as zf:
            zf.writestr("qualquer.txt", "nada")
        rel = validar(caminho)
        self.assertIn("container.xml", rel.invalido)

    def test_arquivo_inexistente(self):
        rel = validar(self.caminho("nao-existe.epub"))
        self.assertTrue(rel.invalido)


class LinhaDeComando(Base):
    def test_codigo_de_saida_por_situacao(self):
        boa = apoio.conforme(self.caminho("boa.epub"))
        ruim = apoio.com_defeitos(self.caminho("ruim.epub"))
        quebrado = self.caminho("quebrado.epub")
        with open(quebrado, "w", encoding="utf-8") as f:
            f.write("x")

        self.assertEqual(main([boa]), 0)
        self.assertEqual(main([ruim]), 1)
        self.assertEqual(main([quebrado]), 2)

    def test_json_e_valido(self):
        boa = apoio.conforme(self.caminho("boa.epub"))
        import io
        from contextlib import redirect_stdout

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            main([boa, "--json"])
        dados = json.loads(buffer.getvalue())
        self.assertEqual(len(dados), 1)
        self.assertTrue(dados[0]["aprovado"])
        self.assertEqual(dados[0]["total_erros"], 0)

    def test_so_erros_omite_avisos(self):
        ruim = apoio.com_defeitos(self.caminho("ruim.epub"))
        import io
        from contextlib import redirect_stdout

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            main([ruim, "--json", "--so-erros"])
        dados = json.loads(buffer.getvalue())
        niveis = {o["nivel"] for o in dados[0]["ocorrencias"]}
        self.assertNotIn("aviso", niveis)


if __name__ == "__main__":
    unittest.main()
