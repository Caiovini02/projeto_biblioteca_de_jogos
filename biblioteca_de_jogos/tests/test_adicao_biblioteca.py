"""Testes da rota de adição de jogos à biblioteca (#120 e #121)."""

from projeto import biblioteca
from tests.test_biblioteca import TesteComBiblioteca

URL = "/biblioteca/adicionar/1"


class TesteAdicaoABiblioteca(TesteComBiblioteca):
    def test_adiciona_o_jogo_e_vai_para_a_biblioteca(self):
        self.entrar()
        resposta = self.cliente.post(URL)
        self.assertEqual(resposta.headers["Location"], "/biblioteca")
        self.assertEqual(biblioteca.ids_na_biblioteca(self.ana["id"]), [1])
        self.assertIn("Alfa foi adicionado à sua biblioteca.", self.cliente.get("/biblioteca").text)

    def test_sem_login_vai_para_o_login_e_nao_grava(self):
        resposta = self.cliente.post(URL)
        self.assertEqual(resposta.headers["Location"], "/login")
        self.assertFalse(self.caminho_biblioteca.exists())

    def test_jogo_inexistente_mostra_erro_e_nao_grava(self):
        self.entrar()
        resposta = self.cliente.post("/biblioteca/adicionar/99")
        self.assertEqual(resposta.headers["Location"], "/biblioteca")
        self.assertIn("Esse jogo não está mais no catálogo.", self.cliente.get("/biblioteca").text)
        self.assertFalse(self.caminho_biblioteca.exists())

    def test_jogo_repetido_mostra_aviso_e_nao_duplica(self):
        self.entrar()
        self.cliente.post(URL)
        self.cliente.get("/biblioteca")
        self.cliente.post(URL)
        self.assertIn("Alfa já está na sua biblioteca.", self.cliente.get("/biblioteca").text)
        self.assertEqual(biblioteca.ids_na_biblioteca(self.ana["id"]), [1])

    def test_usuario_vem_da_sessao_e_nao_do_formulario(self):
        self.entrar()
        self.cliente.post(URL, data={"usuario_id": self.bia["id"]})
        self.assertEqual(biblioteca.ids_na_biblioteca(self.ana["id"]), [1])
        self.assertEqual(biblioteca.ids_na_biblioteca(self.bia["id"]), [])

    def test_volta_para_a_pagina_de_origem(self):
        self.entrar()
        resposta = self.cliente.post(URL, data={"next": "/jogo/1"})
        self.assertEqual(resposta.headers["Location"], "/jogo/1")

    def test_destino_externo_e_ignorado(self):
        self.entrar()
        resposta = self.cliente.post(URL, data={"next": "https://exemplo.com/"})
        self.assertEqual(resposta.headers["Location"], "/biblioteca")

    def test_get_nao_e_aceito(self):
        self.entrar()
        self.assertEqual(self.cliente.get(URL).status_code, 405)
        self.assertEqual(biblioteca.ids_na_biblioteca(self.ana["id"]), [])
