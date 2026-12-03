import csv

from projeto import catalogo, models
from projeto.forms import ler_jogo, validar_jogo
from tests.test_biblioteca import TesteComBiblioteca

NOVO = {
    "titulo": "Delta",
    "genero": "RPG",
    "desenvolvedora": "Estúdio D",
    "ano": "2024",
    "preco": "199.90",
    "desconto": "10",
    "capa": "/static/img/capas/delta.jpg",
    "descricao": "Descrição, com vírgula",
}


class TesteValidacaoDoJogo(TesteComBiblioteca):
    def validar(self, **campos):
        return validar_jogo(ler_jogo({**NOVO, **campos}))

    def test_dados_validos(self):
        self.assertEqual(self.validar(), [])

    def test_campos_opcionais_podem_ficar_vazios(self):
        self.assertEqual(self.validar(desenvolvedora="", ano="", capa=""), [])

    def test_campos_obrigatorios(self):
        self.assertEqual(
            validar_jogo(ler_jogo({})),
            [
                "Informe o título.",
                "Informe o gênero.",
                "Informe o preço.",
                "O desconto deve ser um número inteiro de 0 a 100.",
                "Informe a descrição.",
            ],
        )

    def test_so_espacos_conta_como_vazio(self):
        self.assertEqual(self.validar(titulo="   "), ["Informe o título."])

    def test_preco(self):
        for preco in ("0", "59", "59.9", "59,90", "99999.99"):
            self.assertEqual(self.validar(preco=preco), [], preco)
        for preco in ("-1", "abc", "nan", "inf", "1e5", "10.999", "1.234,56", "100000"):
            self.assertEqual(self.validar(preco=preco), ["Informe um preço válido, como 199,90."], preco)

    def test_desconto(self):
        for desconto in ("0", "100"):
            self.assertEqual(self.validar(desconto=desconto), [], desconto)
        for desconto in ("", "-1", "101", "10.5", "abc"):
            self.assertEqual(len(self.validar(desconto=desconto)), 1, desconto)

    def test_ano(self):
        for ano in ("1950", "2100"):
            self.assertEqual(self.validar(ano=ano), [], ano)
        for ano in ("1949", "2101", "24", "abcd"):
            self.assertEqual(len(self.validar(ano=ano)), 1, ano)

    def test_capa(self):
        for capa in ("/static/img/a.jpg", "http://exemplo.com/a.jpg", "https://exemplo.com/a.jpg"):
            self.assertEqual(self.validar(capa=capa), [], capa)
        for capa in ("a.jpg", "javascript:alert(1)", "C:\\a.jpg"):
            self.assertEqual(len(self.validar(capa=capa)), 1, capa)


class TesteArmazenamentoDoCatalogo(TesteComBiblioteca):
    def test_salvar_acrescenta_o_jogo_e_mantem_os_outros(self):
        antes = catalogo.carregar_jogos()
        novo = catalogo.salvar_no_catalogo(ler_jogo(NOVO))
        self.assertEqual(novo["id"], 4)

        jogos = catalogo.carregar_jogos()
        self.assertEqual(jogos[:3], antes)
        self.assertEqual(jogos[3]["titulo"], "Delta")
        self.assertEqual(jogos[3]["preco"], 199.9)
        self.assertEqual(jogos[3]["preco_final"], 179.91)
        self.assertEqual(jogos[3]["avaliacoes"], 0)
        self.assertEqual(jogos[3]["descricao"], "Descrição, com vírgula")

    def test_salvar_grava_uma_linha_por_jogo(self):
        catalogo.salvar_no_catalogo(ler_jogo({**NOVO, "preco": "59,9", "descricao": "Linha 1\r\nLinha 2"}))
        linhas = self.caminho_jogos.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(linhas), 5)
        self.assertEqual(
            next(csv.reader([linhas[4]])),
            ["4", "Delta", "RPG", "Estúdio D", "2024", "59.90", "10", "0", "0",
             "/static/img/capas/delta.jpg", "Linha 1 Linha 2"],
        )

    def test_salvar_em_catalogo_vazio(self):
        self.caminho_jogos.unlink()
        self.assertEqual(catalogo.salvar_no_catalogo(ler_jogo(NOVO))["id"], 1)
        self.assertEqual(len(catalogo.carregar_jogos()), 1)

    def test_genero_existente_e_reaproveitado(self):
        novo = catalogo.salvar_no_catalogo(ler_jogo({**NOVO, "genero": "acao"}))
        self.assertEqual(novo["genero"], "Ação")

    def test_titulo_repetido_no_mesmo_ano_e_recusado(self):
        with self.assertRaises(catalogo.JogoJaCadastrado):
            catalogo.salvar_no_catalogo(ler_jogo({**NOVO, "titulo": "ALFA", "ano": "2020"}))
        self.assertEqual(len(catalogo.carregar_jogos()), 3)

    def test_titulo_repetido_em_outro_ano_e_aceito(self):
        catalogo.salvar_no_catalogo(ler_jogo({**NOVO, "titulo": "Alfa", "ano": "2005"}))
        self.assertEqual(len(catalogo.carregar_jogos()), 4)

    def test_remover(self):
        self.assertTrue(catalogo.remover_do_catalogo(2))
        self.assertFalse(catalogo.remover_do_catalogo(2))
        self.assertEqual([j["id"] for j in catalogo.carregar_jogos()], [1, 3])


class TesteComAdmin(TesteComBiblioteca):
    def setUp(self):
        super().setUp()
        models.cadastrar_usuario("Adm", "adm@exemplo.com", "segredo123", perfil="admin")

    def entrar_como_admin(self):
        self.entrar(email="adm@exemplo.com")


class TestePaginaDeCadastroDeJogos(TesteComAdmin):
    def test_sem_login_vai_para_o_login_e_nao_grava(self):
        for resposta in (self.cliente.get("/admin/jogos/novo"), self.cliente.post("/admin/jogos/novo", data=NOVO)):
            self.assertEqual(resposta.headers["Location"], "/login")
        self.assertEqual(len(catalogo.carregar_jogos()), 3)

    def test_usuario_comum_vai_para_a_homepage_e_nao_grava(self):
        self.entrar()
        for resposta in (self.cliente.get("/admin/jogos/novo"), self.cliente.post("/admin/jogos/novo", data=NOVO)):
            self.assertEqual(resposta.headers["Location"], "/")
        self.assertEqual(len(catalogo.carregar_jogos()), 3)

    def test_botao_de_acesso_so_aparece_para_admin(self):
        link = 'href="/admin/jogos/novo"'
        self.assertNotIn(link, self.cliente.get("/").text)
        self.entrar()
        self.assertNotIn(link, self.cliente.get("/").text)
        self.cliente.post("/logout")
        self.entrar_como_admin()
        self.assertIn(link, self.cliente.get("/").text)

    def test_formulario_vazio(self):
        self.entrar_como_admin()
        resposta = self.cliente.get("/admin/jogos/novo")
        self.assertEqual(resposta.status_code, 200)
        self.assertIn('action="/admin/jogos/novo" method="post"', resposta.text)
        for campo in NOVO:
            self.assertIn(f'name="{campo}"', resposta.text)

    def test_cadastro_valido_aparece_no_catalogo(self):
        self.entrar_como_admin()
        resposta = self.cliente.post("/admin/jogos/novo", data=NOVO)
        self.assertEqual(resposta.headers["Location"], "/jogo/4")
        self.assertIn("Delta foi adicionado ao catálogo.", self.cliente.get("/jogo/4").text)
        self.assertIn('href="/jogo/4"', self.cliente.get("/").text)

    def test_erro_mostra_mensagem_e_mantem_os_campos(self):
        self.entrar_como_admin()
        html = self.cliente.post("/admin/jogos/novo", data={**NOVO, "preco": "abc"}).text
        self.assertIn("Informe um preço válido, como 199,90.", html)
        self.assertIn('value="Delta"', html)
        self.assertIn("Descrição, com vírgula</textarea>", html)
        self.assertEqual(len(catalogo.carregar_jogos()), 3)

    def test_jogo_repetido_mostra_mensagem(self):
        self.entrar_como_admin()
        self.cliente.post("/admin/jogos/novo", data=NOVO)
        html = self.cliente.post("/admin/jogos/novo", data=NOVO).text
        self.assertIn("Já existe um jogo com esse título e ano no catálogo.", html)
        self.assertEqual(len(catalogo.carregar_jogos()), 4)
