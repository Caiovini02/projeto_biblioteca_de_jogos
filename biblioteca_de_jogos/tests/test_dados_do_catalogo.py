from pathlib import Path
from unittest import TestCase, mock

from projeto import app, catalogo, routes
from projeto.forms import ler_jogo, validar_jogo
from tests.test_biblioteca import TesteComBiblioteca

PASTA_DO_PROJETO = Path(app.root_path)


class TesteDadosDoCatalogo(TestCase):
    def setUp(self):
        self.jogos = catalogo.carregar_jogos()

    def test_tem_pelo_menos_35_jogos_com_ids_unicos(self):
        ids = [jogo["id"] for jogo in self.jogos]
        self.assertGreaterEqual(len(ids), 35)
        self.assertEqual(len(ids), len(set(ids)))

    def test_todos_os_jogos_tem_arquivo_de_capa(self):
        for jogo in self.jogos:
            with self.subTest(jogo["titulo"]):
                self.assertTrue((PASTA_DO_PROJETO / jogo["capa"].lstrip("/")).is_file())

    def test_todos_os_jogos_passam_na_validacao_do_cadastro(self):
        for jogo in self.jogos:
            with self.subTest(jogo["titulo"]):
                self.assertEqual(validar_jogo(ler_jogo({campo: str(valor) for campo, valor in jogo.items()})), [])

    def test_escolha_do_momento_existe_no_catalogo(self):
        self.assertEqual(catalogo.buscar_jogo_por_id(catalogo.ESCOLHA_DO_MOMENTO)["titulo"], "Grand Theft Auto VI")
        self.assertTrue((PASTA_DO_PROJETO / "static" / catalogo.FUNDO_DA_ESCOLHA).is_file())


class TesteEscolhaDoMomento(TesteComBiblioteca):
    def setUp(self):
        super().setUp()
        trocar_escolha = mock.patch.object(routes, "ESCOLHA_DO_MOMENTO", 2)
        trocar_escolha.start()
        self.addCleanup(trocar_escolha.stop)

    def test_homepage_mostra_a_escolha_fora_do_carrossel(self):
        html = self.cliente.get("/").text
        escolha = html[html.index('id="escolha"'):html.index('id="hero"')]
        carrossel = html[html.index('id="hero"'):html.index('id="trending"')]
        self.assertIn('<h2 id="escolha-titulo">Beta Dois</h2>', escolha)
        self.assertIn(catalogo.FRASE_DA_ESCOLHA, escolha)
        self.assertIn('href="/jogo/2"', escolha)
        self.assertIn('action="/carrinho/adicionar/2"', escolha)
        self.assertNotIn("Beta Dois", carrossel)
        self.assertIn('href="#escolha"', html)

    def test_catalogo_filtrado_nao_mostra_a_escolha(self):
        self.assertNotIn('id="escolha"', self.cliente.get("/?genero=RPG").text)

    def test_sem_o_jogo_no_catalogo_a_secao_some(self):
        catalogo.remover_do_catalogo(2)
        html = self.cliente.get("/").text
        self.assertNotIn('id="escolha"', html)
        self.assertNotIn('href="#escolha"', html)
