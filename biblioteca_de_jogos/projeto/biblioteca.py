import csv
from pathlib import Path

from projeto.catalogo import carregar_jogos

CAMINHO_BIBLIOTECA = Path(__file__).resolve().parent.parent / "data" / "biblioteca.csv"

CAMPOS = ["usuario_id", "jogo_id"]


# /-------------------------Funcionalidades da Biblioteca-------------------------\ 

def _carregar_registros():
    if not CAMINHO_BIBLIOTECA.exists():
        return []
    with CAMINHO_BIBLIOTECA.open(encoding="utf-8", newline="") as arquivo:
        return [
            {campo: int(registro[campo]) for campo in CAMPOS}
            for registro in csv.DictReader(arquivo)
        ]


def _salvar_registros(registros):
    CAMINHO_BIBLIOTECA.parent.mkdir(parents=True, exist_ok=True)
    with CAMINHO_BIBLIOTECA.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS)
        escritor.writeheader()
        escritor.writerows(registros)


def ids_na_biblioteca(usuario_id):
    return [
        registro["jogo_id"]
        for registro in _carregar_registros()
        if registro["usuario_id"] == usuario_id
    ]


def salvar_na_biblioteca(usuario_id, jogo_id):
    registros = _carregar_registros()
    novo = {"usuario_id": usuario_id, "jogo_id": jogo_id}
    if novo in registros:
        return False
    _salvar_registros(registros + [novo])
    return True


def remover_das_bibliotecas(jogo_id):
    """Tira o jogo da biblioteca de todos os usuários, usado na exclusão do catálogo."""
    registros = _carregar_registros()
    restantes = [registro for registro in registros if registro["jogo_id"] != jogo_id]
    if len(restantes) != len(registros):
        _salvar_registros(restantes)


def carregar_biblioteca(usuario_id):
    por_id = {jogo["id"]: jogo for jogo in carregar_jogos()}
    return [por_id[i] for i in ids_na_biblioteca(usuario_id) if i in por_id]
