# /-------------------------Carrinho de compras (a "loja" da Nimbox)-------------------------\ 

from urllib.parse import urlsplit

from flask import session

from projeto import app
from projeto.catalogo import carregar_jogos

CHAVE_CARRINHO = "carrinho"


# /-------------------------Ids guardados na sessão-------------------------\ 

def ids_no_carrinho():
    bruto = session.get(CHAVE_CARRINHO)
    if not isinstance(bruto, list):
        return []
    ids = []
    for valor in bruto:
        if isinstance(valor, int) and not isinstance(valor, bool) and valor not in ids:
            ids.append(valor)
    return ids


def guardar_ids(ids):
    session[CHAVE_CARRINHO] = list(ids)


def adicionar_jogo(jogo_id):
    ids = ids_no_carrinho()
    if jogo_id in ids:
        return False
    guardar_ids(ids + [jogo_id])
    return True


def remover_jogo(jogo_id):
    ids = ids_no_carrinho()
    if jogo_id not in ids:
        return False
    guardar_ids([i for i in ids if i != jogo_id])
    return True


def esvaziar():
    session.pop(CHAVE_CARRINHO, None)


# /-------------------------Itens e totais-------------------------\ 

def listar_itens():
    ids = ids_no_carrinho()
    if not ids:
        return []
    por_id = {jogo["id"]: jogo for jogo in carregar_jogos()}
    return [por_id[i] for i in ids if i in por_id]


def calcular_total(itens):
    subtotal = round(sum(jogo["preco"] for jogo in itens), 2)
    total = round(sum(jogo["preco_final"] for jogo in itens), 2)
    return {
        "quantidade": len(itens),
        "subtotal": subtotal,
        "economia": round(subtotal - total, 2),
        "total": total,
    }


# /-------------------------Redirecionamento seguro-------------------------\ 

def destino_seguro(destino, padrao):
    if not destino or "\\" in destino or any(ord(c) < 32 for c in destino):
        return padrao
    partes = urlsplit(destino)
    if partes.scheme or partes.netloc or not destino.startswith("/") or destino.startswith("//"):
        return padrao
    return destino


# /-------------------------Carrinho disponível nos templates-------------------------\ 

@app.context_processor
def disponibilizar_carrinho_nos_templates():
    itens = listar_itens()
    return {
        "carrinho_itens": itens,
        "carrinho_qtd": len(itens),
        "carrinho_ids": {jogo["id"] for jogo in itens},
        "carrinho_resumo": calcular_total(itens),
        "loja_exige_login": app.config.get("LOJA_EXIGE_LOGIN", True),
    }
