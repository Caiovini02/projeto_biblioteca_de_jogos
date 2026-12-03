from pathlib import Path
from unittest import mock

from projeto import biblioteca, catalogo, models
from tests.base import TesteComUsuarios

CATALOGO = (
    "id,titulo,genero,desenvolvedora,ano,preco,desconto,avaliacao,avaliacoes,capa,descricao\n"
    "1,Alfa,RPG,Estúdio A,2020,10,0,4,1,/static/img/capas/alfa.jpg,\n"
    "2,Beta Dois,Ação,,,20,0,4,1,,\n"
    "3,Gama,Aventura,Estúdio C,2022,30,0,4,1,,\n"
)


class TesteComBiblioteca(TesteComUsuarios):
    def setUp(self):
        super().setUp()
        pasta = self.caminho_csv.parent
        self.caminho_biblioteca = Path(pasta) / "biblioteca.csv"
        self.caminho_jogos = Path(pasta) / "jogos.csv"
        self.caminho_jogos.write_text(CATALOGO, encoding="utf-8")

        for modulo, nome, caminho in (
            (biblioteca, "CAMINHO_BIBLIOTECA", self.caminho_biblioteca),
            (catalogo, "CAMINHO_JOGOS", self.caminho_jogos),
        ):
            trocar_caminho = mock.patch.object(modulo, nome, caminho)
            trocar_caminho.start()
            self.addCleanup(trocar_caminho.stop)

        self.ana = self.cadastrar_ana()
        self.bia = models.cadastrar_usuario("Bia", "bia@exemplo.com", "segredo123")


class TesteArmazenamentoDaBiblioteca(TesteComBiblioteca):
    def test_sem_arquivo_a_biblioteca_e_vazia(self):
        self.assertEqual(biblioteca.ids_na_biblioteca(1), [])
        self.assertEqual(biblioteca.carregar_biblioteca(1), [])

    def test_salvar_cria_o_arquivo_com_a_associacao(self):
        self.assertTrue(biblioteca.salvar_na_biblioteca(1, 3))
        self.assertEqual(
            self.caminho_biblioteca.read_text(encoding="utf-8").splitlines(),
            ["usuario_id,jogo_id", "1,3"],
        )

    def test_salvar_nao_duplica_o_jogo_do_mesmo_usuario(self):
        self.assertTrue(biblioteca.salvar_na_biblioteca(1, 3))
        self.assertFalse(biblioteca.salvar_na_biblioteca(1, 3))
        self.assertTrue(biblioteca.salvar_na_biblioteca(2, 3))
        self.assertEqual(biblioteca.ids_na_biblioteca(1), [3])
        self.assertEqual(biblioteca.ids_na_biblioteca(2), [3])

    def test_carregar_mantem_a_ordem_de_inclusao(self):
        biblioteca.salvar_na_biblioteca(1, 3)
        biblioteca.salvar_na_biblioteca(1, 1)
        self.assertEqual([j["titulo"] for j in biblioteca.carregar_biblioteca(1)], ["Gama", "Alfa"])

    def test_carregar_ignora_jogo_fora_do_catalogo(self):
        biblioteca.salvar_na_biblioteca(1, 99)
        biblioteca.salvar_na_biblioteca(1, 1)
        self.assertEqual([j["id"] for j in biblioteca.carregar_biblioteca(1)], [1])


class TestePaginaDaBiblioteca(TesteComBiblioteca):
    def test_sem_login_redireciona_para_o_login(self):
        resposta = self.cliente.get("/biblioteca")
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(resposta.headers["Location"], "/login")

    def test_biblioteca_vazia_mostra_mensagem_e_link_do_catalogo(self):
        self.entrar()
        resposta = self.cliente.get("/biblioteca")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("Sua biblioteca está vazia", resposta.text)
        self.assertIn('class="biblioteca-explorar" href="/#catalog"', resposta.text)
        self.assertNotIn("biblioteca-jogos", resposta.text)

    def test_mostra_os_jogos_do_usuario(self):
        biblioteca.salvar_na_biblioteca(self.ana["id"], 1)
        biblioteca.salvar_na_biblioteca(self.ana["id"], 2)
        self.entrar()
        html = self.cliente.get("/biblioteca").text
        self.assertIn("<h2>Alfa</h2>", html)
        self.assertIn("<h2>Beta Dois</h2>", html)
        self.assertIn('href="/jogo/1"', html)
        self.assertIn('src="/static/img/capas/alfa.jpg"', html)
        self.assertIn("<small>2 jogos</small>", html)
        self.assertNotIn("Gama", html)
        self.assertNotIn("Sua biblioteca está vazia", html)

    def test_cada_usuario_ve_somente_a_propria_biblioteca(self):
        biblioteca.salvar_na_biblioteca(self.ana["id"], 1)
        biblioteca.salvar_na_biblioteca(self.bia["id"], 3)

        cliente_bia = self.app.test_client()
        self.entrar()
        self.entrar(cliente_bia, email="bia@exemplo.com")

        da_ana = self.cliente.get(f"/biblioteca?usuario_id={self.bia['id']}").text
        self.assertIn("<h2>Alfa</h2>", da_ana)
        self.assertNotIn("<h2>Gama</h2>", da_ana)

        da_bia = cliente_bia.get("/biblioteca").text
        self.assertIn("<h2>Gama</h2>", da_bia)
        self.assertNotIn("<h2>Alfa</h2>", da_bia)

    def test_pagina_nao_fica_em_cache_apos_o_logout(self):
        self.entrar()
        self.assertEqual(self.cliente.get("/biblioteca").headers["Cache-Control"], "no-store")
        self.cliente.post("/logout")
        self.assertEqual(self.cliente.get("/biblioteca").status_code, 302)

    def test_links_para_a_biblioteca_so_aparecem_com_login(self):
        for caminho in ("/", "/jogo/1"):
            self.assertNotIn('href="/biblioteca"', self.cliente.get(caminho).text)
        self.entrar()
        for caminho in ("/", "/jogo/1"):
            self.assertIn('href="/biblioteca"', self.cliente.get(caminho).text)
