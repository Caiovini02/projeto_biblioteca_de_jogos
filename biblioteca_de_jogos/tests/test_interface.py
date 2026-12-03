from projeto import models
from tests.test_biblioteca import TesteComBiblioteca


class TesteRodape(TesteComBiblioteca):
    def rodape(self, caminho):
        html = self.cliente.get(caminho).text
        self.assertEqual(html.count("<footer"), 1, caminho)
        return html[html.index("<footer"):html.index("</footer>")]

    def test_todas_as_paginas_usam_o_mesmo_rodape(self):
        paginas_abertas = ("/", "/?genero=RPG", "/?busca=zzz", "/jogo/1", "/login", "/cadastro")
        self.assertEqual(len({self.rodape(caminho) for caminho in paginas_abertas}), 1)

        models.cadastrar_usuario("Adm", "adm@exemplo.com", "segredo123", perfil="admin")
        self.entrar(email="adm@exemplo.com")
        paginas_internas = ("/", "/biblioteca", "/admin/jogos/novo", "/admin/jogos/1/editar")
        self.assertEqual(len({self.rodape(caminho) for caminho in paginas_internas}), 1)

    def test_links_da_conta_mudam_com_o_login(self):
        visitante = self.rodape("/")
        self.assertIn('href="/login"', visitante)
        self.assertNotIn('href="/biblioteca"', visitante)

        self.entrar()
        usuario = self.rodape("/")
        self.assertIn('href="/biblioteca"', usuario)
        self.assertNotIn('href="/login"', usuario)
        self.assertNotIn('href="/admin/jogos/novo"', usuario)


class TesteCarrossel(TesteComBiblioteca):
    def test_cada_destaque_tem_o_seu_ima_e_o_seu_ponto(self):
        html = self.cliente.get("/").text
        self.assertIn('style="--total: 3"', html)
        self.assertEqual(html.count('class="destaque-ima"'), 3)
        for posicao in range(3):
            self.assertIn(f'href="#destaque-{posicao + 1}" style="--posicao: {posicao}"', html)

    def test_carrossel_funciona_sem_javascript(self):
        self.assertNotIn("<script", self.cliente.get("/").text)

    def test_catalogo_filtrado_nao_mostra_o_carrossel(self):
        self.assertNotIn('class="carrossel"', self.cliente.get("/?genero=RPG").text)
