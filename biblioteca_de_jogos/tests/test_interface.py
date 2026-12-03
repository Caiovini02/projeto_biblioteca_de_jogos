import re
from unittest import mock

from projeto import models, routes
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


class TesteMelhoresAvaliacoes(TesteComBiblioteca):
    def test_ordena_pela_nota_e_nao_pela_quantidade(self):
        csv = self.caminho_jogos.read_text(encoding="utf-8")
        csv = csv.replace("10,0,4,1,", "10,0,4.1,9000,").replace("30,0,4,1,", "30,0,4.9,5,")
        self.caminho_jogos.write_text(csv, encoding="utf-8")
        html = self.cliente.get("/").text
        secao = html[html.index('id="trending"'):html.index('id="catalog"')]
        self.assertIn("<h2>Melhores Avaliações</h2>", secao)
        self.assertEqual(re.findall(r"<h3>(.*?)</h3>", secao), ["Gama", "Alfa", "Beta Dois"])


class TesteCarrossel(TesteComBiblioteca):
    def test_cada_destaque_tem_o_seu_ima_e_o_seu_ponto(self):
        html = self.cliente.get("/").text
        self.assertIn('style="--total: 3"', html)
        self.assertEqual(html.count('class="destaque-ima"'), 3)
        for posicao in range(3):
            self.assertIn(f'href="#destaque-{posicao + 1}" style="--posicao: {posicao}"', html)

    def test_destaques_sao_os_lancamentos_mais_recentes(self):
        linhas = [f"{i},Jogo {i},RPG,,{ano},10,0,5,1,," for i, ano in enumerate((2019, 2026, "", 2025, 2026, 2024, 2023), 1)]
        cabecalho = self.caminho_jogos.read_text(encoding="utf-8").splitlines()[0]
        self.caminho_jogos.write_text("\n".join([cabecalho, *linhas]), encoding="utf-8")

        with mock.patch.object(routes, "ESCOLHA_DO_MOMENTO", 2):
            html = self.cliente.get("/").text
        carrossel = html[html.index('id="hero"'):html.index('id="trending"')]
        self.assertEqual(re.findall(r'<h3 class="destaque-titulo">(.*?)</h3>', carrossel), ["Jogo 5", "Jogo 4", "Jogo 6", "Jogo 7", "Jogo 1"])
        self.assertIn("Lançamento 2026", carrossel)

    def test_carrossel_funciona_sem_javascript(self):
        self.assertNotIn("<script", self.cliente.get("/").text)

    def test_catalogo_filtrado_nao_mostra_o_carrossel(self):
        self.assertNotIn('class="carrossel"', self.cliente.get("/?genero=RPG").text)
