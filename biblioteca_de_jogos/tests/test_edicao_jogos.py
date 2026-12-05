"""Testes da edição de jogos pelo administrador (#105 e #106)."""

from projeto import catalogo
from projeto.forms import ler_jogo
from tests.test_cadastro_jogos import NOVO, TesteComAdmin

URL = "/admin/jogos/1/editar"


class TesteAtualizacaoNoCatalogo(TesteComAdmin):
    def atualizar(self, jogo_id=1, **campos):
        return catalogo.atualizar_no_catalogo(jogo_id, ler_jogo({**NOVO, **campos}))

    def test_altera_so_o_jogo_escolhido(self):
        antes = catalogo.carregar_jogos()
        self.atualizar(preco="59,9")

        jogos = catalogo.carregar_jogos()
        self.assertEqual(len(jogos), 3)
        self.assertEqual(jogos[1:], antes[1:])
        self.assertEqual(jogos[0]["titulo"], "Delta")
        self.assertEqual(jogos[0]["preco"], 59.9)
        self.assertEqual(jogos[0]["preco_final"], 53.91)
        self.assertEqual(jogos[0]["descricao"], "Descrição, com vírgula")

    def test_mantem_id_e_avaliacoes(self):
        jogo = self.atualizar()
        self.assertEqual(jogo["id"], 1)
        salvo = catalogo.buscar_jogo_por_id(1)
        self.assertEqual((salvo["avaliacao"], salvo["avaliacoes"]), (4.0, 1))

    def test_manter_o_mesmo_titulo_e_ano_e_permitido(self):
        self.atualizar(titulo="Alfa", ano="2020")
        self.assertEqual(catalogo.buscar_jogo_por_id(1)["genero"], "RPG")

    def test_titulo_e_ano_de_outro_jogo_e_recusado(self):
        antes = catalogo.carregar_jogos()
        with self.assertRaises(catalogo.JogoJaCadastrado):
            self.atualizar(titulo="GAMA", ano="2022")
        self.assertEqual(catalogo.carregar_jogos(), antes)

    def test_genero_de_outro_jogo_e_reaproveitado(self):
        self.assertEqual(self.atualizar(genero="acao")["genero"], "Ação")

    def test_genero_que_so_o_jogo_usa_pode_ser_corrigido(self):
        self.assertEqual(self.atualizar(genero="Rpg")["genero"], "Rpg")

    def test_jogo_inexistente_nao_grava(self):
        antes = catalogo.carregar_jogos()
        self.assertIsNone(self.atualizar(jogo_id=99))
        self.assertEqual(catalogo.carregar_jogos(), antes)


class TestePaginaDeEdicaoDeJogos(TesteComAdmin):
    def test_formulario_envia_para_a_rota_de_edicao(self):
        self.entrar_como_admin()
        html = self.cliente.get(URL).text
        self.assertIn(f'action="{URL}" method="post"', html)
        self.assertIn('<button class="botao-salvar" type="submit">', html)
        self.assertIn('value="Alfa"', html)

    def test_edicao_valida_grava_e_vai_para_os_detalhes(self):
        self.entrar_como_admin()
        resposta = self.cliente.post(URL, data=NOVO)
        self.assertEqual(resposta.headers["Location"], "/jogo/1")
        self.assertIn("Delta foi atualizado.", self.cliente.get("/jogo/1").text)
        self.assertEqual(catalogo.buscar_jogo_por_id(1)["titulo"], "Delta")

    def test_erro_mostra_mensagem_mantem_os_campos_e_nao_grava(self):
        self.entrar_como_admin()
        antes = catalogo.carregar_jogos()
        resposta = self.cliente.post(URL, data={**NOVO, "preco": "abc"})
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("Informe um preço válido, como 199,90.", resposta.text)
        self.assertIn('value="Delta"', resposta.text)
        self.assertIn(f'action="{URL}"', resposta.text)
        self.assertEqual(catalogo.carregar_jogos(), antes)

    def test_jogo_repetido_mostra_mensagem(self):
        self.entrar_como_admin()
        html = self.cliente.post(URL, data={**NOVO, "titulo": "Gama", "ano": "2022"}).text
        self.assertIn("Já existe um jogo com esse título e ano no catálogo.", html)
        self.assertEqual(catalogo.buscar_jogo_por_id(1)["titulo"], "Alfa")

    def test_sem_login_vai_para_o_login_e_nao_grava(self):
        resposta = self.cliente.post(URL, data=NOVO)
        self.assertEqual(resposta.headers["Location"], "/login")
        self.assertEqual(catalogo.buscar_jogo_por_id(1)["titulo"], "Alfa")

    def test_usuario_comum_vai_para_a_homepage_e_nao_grava(self):
        self.entrar()
        resposta = self.cliente.post(URL, data=NOVO)
        self.assertEqual(resposta.headers["Location"], "/")
        self.assertEqual(catalogo.buscar_jogo_por_id(1)["titulo"], "Alfa")

    def test_jogo_inexistente_retorna_404(self):
        self.entrar_como_admin()
        resposta = self.cliente.post("/admin/jogos/99/editar", data=NOVO)
        self.assertEqual(resposta.status_code, 404)
