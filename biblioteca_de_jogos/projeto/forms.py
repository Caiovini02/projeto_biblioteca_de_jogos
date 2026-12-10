# /-------------------------Validação dos formulários-------------------------\ 

import re

from projeto.avaliacoes import NOTA_MAXIMA, NOTA_MINIMA, NotaInvalida, converter_nota
from projeto.autenticacao import eh_admin

TAMANHO_MINIMO_SENHA = 8
_FORMATO_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

CAMPOS_JOGO = (
    "titulo",
    "genero",
    "desenvolvedora",
    "ano",
    "preco",
    "desconto",
    "capa",
    "descricao",
)
ANO_MINIMO = 1950
ANO_MAXIMO = 2100
_FORMATO_ANO = re.compile(r"[0-9]{4}")
_FORMATO_PRECO = re.compile(r"[0-9]{1,5}([.,][0-9]{1,2})?")
_FORMATO_DESCONTO = re.compile(r"[0-9]{1,3}")
_INICIOS_DE_CAPA = ("/static/", "http://", "https://")


# /-------------------------Formulário de cadastro-------------------------\ 

def _vazio(valor):
    """True se o campo não foi enviado ou só tem espaços."""
    return not valor or not valor.strip()


def validar_cadastro(nome, email, senha, confirmacao):
    erros = []

    if _vazio(nome):
        erros.append("Informe o nome.")

    if _vazio(email):
        erros.append("Informe o e-mail.")
    elif not _FORMATO_EMAIL.match(email):
        erros.append("Informe um e-mail válido.")

    if not senha:
        erros.append("Informe a senha.")
    elif len(senha) < TAMANHO_MINIMO_SENHA:
        erros.append(f"A senha deve ter pelo menos {TAMANHO_MINIMO_SENHA} caracteres.")

    if not confirmacao:
        erros.append("Confirme a senha.")
    elif senha and senha != confirmacao:
        erros.append("As senhas não conferem.")

    return erros


# /-------------------------Formulário de Jogo-------------------------\ 

def ler_jogo(formulario):
    return {campo: " ".join(formulario.get(campo, "").split()) for campo in CAMPOS_JOGO}


def validar_jogo(dados):
    erros = []

    if not dados["titulo"]:
        erros.append("Informe o título.")

    if not dados["genero"]:
        erros.append("Informe o gênero.")

    ano = dados["ano"]
    if ano and not (_FORMATO_ANO.fullmatch(ano) and ANO_MINIMO <= int(ano) <= ANO_MAXIMO):
        erros.append(f"O ano de lançamento deve estar entre {ANO_MINIMO} e {ANO_MAXIMO}.")

    if not dados["preco"]:
        erros.append("Informe o preço.")
    elif not _FORMATO_PRECO.fullmatch(dados["preco"]):
        erros.append("Informe um preço válido, como 199,90.")

    desconto = dados["desconto"]
    if not (_FORMATO_DESCONTO.fullmatch(desconto) and int(desconto) <= 100):
        erros.append("O desconto deve ser um número inteiro de 0 a 100.")

    if dados["capa"] and not dados["capa"].startswith(_INICIOS_DE_CAPA):
        erros.append("A capa deve começar com /static/, http:// ou https://.")

    if not dados["descricao"]:
        erros.append("Informe a descrição.")

    return erros

# Validação das avaliações

def validar_avaliacao(usuario, jogo, nota):
    """Valida autenticação, existência do jogo e nota inteira de 0 a 5.

    Qualquer usuário autenticado pode avaliar um jogo,
    independentemente de possuí-lo em sua biblioteca.

    Caso já exista uma avaliação do usuário para o jogo,
    a nota anterior será atualizada.
    """
    if usuario is None:
        return ["Entre na sua conta para avaliar um jogo."]

    if eh_admin(usuario):
        return ["Administradores não podem avaliar jogos."]

    if jogo is None:
        return ["Esse jogo não está mais no catálogo."]
    try:
        converter_nota(nota)
    except NotaInvalida:
        return [
            f"Escolha uma nota de {NOTA_MINIMA} a {NOTA_MAXIMA} estrelas."
        ]
    return []