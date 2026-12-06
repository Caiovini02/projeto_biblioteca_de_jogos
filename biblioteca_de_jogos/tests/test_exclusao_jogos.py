"""Testes das mensagens e do botão da biblioteca (#123) e da exclusão de jogos (#124 a #127)."""

from projeto import biblioteca, catalogo
from tests.test_cadastro_jogos import TesteComAdmin

URL = "/admin/jogos/1/excluir"
ADICIONAR = 'action="/biblioteca/adicionar/1"'


class TesteBotaoDaBiblioteca(TesteComAdmin):
    def test_sem_login_o_botao_nao_aparece(self):
        self.assertNotIn(ADICIONAR, self.cliente.get("/jogo/1").text)

    def test_usuario_logado_ve_o_botao(self):
        self.entrar()
        self.assertIn(ADICIONAR, self.cliente.get("/jogo/1").text)

    def test_adicionar_pela_pagina_mostra_mensagem_e_troca_o_botao(self):
        self.entrar()
        resposta = self.cliente.post("/biblioteca/adicionar/1", data={"next": "/jogo/1?"})
        self.assertEqual(resposta.headers["Location"], "/jogo/1")
        html = self.cliente.get("/jogo/1").text
        self.assertIn("Alfa foi adicionado à sua biblioteca.", html)
        self.assertIn("✓ Na sua biblioteca", html)
        self.assertNotIn(ADICIONAR, html)


class TesteRemocaoDasBibliotecas(TesteComAdmin):
    def test_tira_o_jogo_de_todos_os_usuarios_e_mantem_os_outros(self):
        biblioteca.salvar_na_biblioteca(self.ana["id"], 1)
        biblioteca.salvar_na_biblioteca(self.ana["id"], 2)
        biblioteca.salvar_na_biblioteca(self.bia["id"], 1)
        biblioteca.remover_das_bibliotecas(1)
        self.assertEqual(biblioteca.ids_na_biblioteca(self.ana["id"]), [2])
        self.assertEqual(biblioteca.ids_na_biblioteca(self.bia["id"]), [])

    def test_sem_arquivo_nada_e_criado(self):
        biblioteca.remover_das_bibliotecas(1)
        self.assertFalse(self.caminho_biblioteca.exists())


class TesteExclusaoDeJogos(TesteComAdmin):
    def ids_do_catalogo(self):
        return [jogo["id"] for jogo in catalogo.carregar_jogos()]

    def test_tela_de_edicao_tem_a_opcao_e_a_confirmacao(self):
        self.entrar_como_admin()
        html = self.cliente.get("/admin/jogos/1/editar").text
        self.assertIn('href="#confirmar-exclusao"', html)
        self.assertIn('id="confirmar-exclusao"', html)
        self.assertIn(f'action="{URL}" method="post"', html)
        self.assertNotIn("<script", html)

    def test_admin_exclui_do_catalogo_e_das_bibliotecas(self):
        biblioteca.salvar_na_biblioteca(self.ana["id"], 1)
        self.entrar_como_admin()
        resposta = self.cliente.post(URL)
        self.assertEqual(resposta.headers["Location"], "/")
        self.assertIn("Alfa foi excluído do catálogo.", self.cliente.get("/").text)
        self.assertEqual(self.ids_do_catalogo(), [2, 3])
        self.assertEqual(biblioteca.ids_na_biblioteca(self.ana["id"]), [])

    def test_sem_login_vai_para_o_login_e_nao_exclui(self):
        resposta = self.cliente.post(URL)
        self.assertEqual(resposta.headers["Location"], "/login")
        self.assertEqual(self.ids_do_catalogo(), [1, 2, 3])

    def test_usuario_comum_nao_exclui(self):
        biblioteca.salvar_na_biblioteca(self.ana["id"], 1)
        self.entrar()
        resposta = self.cliente.post(URL)
        self.assertEqual(resposta.headers["Location"], "/")
        self.assertEqual(self.ids_do_catalogo(), [1, 2, 3])
        self.assertEqual(biblioteca.ids_na_biblioteca(self.ana["id"]), [1])

    def test_get_nao_exclui(self):
        self.entrar_como_admin()
        self.assertEqual(self.cliente.get(URL).status_code, 405)
        self.assertEqual(self.ids_do_catalogo(), [1, 2, 3])

    def test_jogo_inexistente_mostra_mensagem_e_nao_apaga_nada(self):
        """#129: informa quando a exclusão não pode ser realizada."""
        biblioteca.salvar_na_biblioteca(self.ana["id"], 1)
        self.entrar_como_admin()
        resposta = self.cliente.post("/admin/jogos/99/excluir")
        self.assertEqual(resposta.headers["Location"], "/")
        self.assertIn(
            "Não foi possível excluir: esse jogo não está mais no catálogo.",
            self.cliente.get("/").text,
        )
        self.assertEqual(self.ids_do_catalogo(), [1, 2, 3])
        self.assertEqual(biblioteca.ids_na_biblioteca(self.ana["id"]), [1])

    def test_excluir_a_escolha_do_momento_nao_quebra_a_homepage(self):
        self.entrar_como_admin()
        with self.subTest("sem o jogo de id 6 no catálogo"):
            self.assertIsNone(catalogo.buscar_jogo_por_id(catalogo.ESCOLHA_DO_MOMENTO))
            resposta = self.cliente.get("/")
            self.assertEqual(resposta.status_code, 200)
            self.assertNotIn('class="escolha-acoes"', resposta.text)
