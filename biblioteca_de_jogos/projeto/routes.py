from flask import (abort, flash, g, redirect, render_template, request, url_for)

from projeto import app

from projeto.catalogo import (
    ESCOLHA_DO_MOMENTO,
    FRASE_DA_ESCOLHA,
    FUNDO_DA_ESCOLHA,
    QUANTIDADE_DE_DESTAQUES,
    JogoJaCadastrado,
    atualizar_no_catalogo,
    buscar_jogo_por_id,
    buscar_por_titulo,
    carregar_jogos,
    filtrar_por_genero,
    filtrar_por_preco,
    filtrar_promocao,
    verificar_preco_maximo,
    listar_generos,
    localizar_genero,
    moeda,
    normalizar_ordenacao,
    ordenar_jogos,
    ordenar_por_lancamento,
    remover_do_catalogo,
    salvar_no_catalogo,
)

from projeto.autenticacao import (
    encerrar_sessao,
    iniciar_sessao,
    verificar_credenciais,
    admin_obrigatorio,
    login_obrigatorio,
)

from projeto.avaliacoes import (
    avaliacoes_com_autor,
    buscar_avaliacao,
    registrar_avaliacao,
    remover_avaliacoes_do_jogo,
)

from projeto.forms import ler_jogo, validar_cadastro, validar_jogo, validar_avaliacao
from projeto.models import EmailJaCadastrado, cadastrar_usuario

from projeto.carrinho import (
    adicionar_jogo,
    calcular_total,
    destino_seguro,
    esvaziar,
    listar_itens,
    remover_jogo,
)

from projeto.biblioteca import (
    carregar_biblioteca,
    ids_na_biblioteca,
    remover_das_bibliotecas,
    salvar_na_biblioteca,
)


# /-------------------------Routes na homepage-------------------------\ 

@app.route("/")
def homepage():
    todos = carregar_jogos()
    generos = listar_generos(todos)
    genero = request.args.get("genero", "").strip()
    busca = request.args.get("busca", "").strip()
    preco = verificar_preco_maximo(request.args.get("preco"))
    ordem = normalizar_ordenacao(request.args.get("ordem"))
    promocoes_on = request.args.get("promo") == "1"
    
    jogos = filtrar_por_genero(todos, genero)
    jogos = buscar_por_titulo(jogos, busca)
    jogos = filtrar_por_preco(jogos, preco)
    jogos = filtrar_promocao(jogos, promocoes_on)
    jogos = ordenar_jogos(jogos, ordem)
    filtrando = bool(genero or busca or preco or promocoes_on)
    demais = [jogo for jogo in todos if jogo["id"] != ESCOLHA_DO_MOMENTO]

    return render_template(
        "homepage.html",
        jogos=jogos,
        generos=generos,
        genero_selecionado=localizar_genero(generos, genero),
        busca=busca,
        preco_selecionado=preco,
        ordem_selecionada=ordem,
        promocoes_on=promocoes_on,
        escolha=None if filtrando else buscar_jogo_por_id(ESCOLHA_DO_MOMENTO),
        fundo_da_escolha=FUNDO_DA_ESCOLHA,
        frase_da_escolha=FRASE_DA_ESCOLHA,
        destaques=[] if filtrando else ordenar_por_lancamento(demais)[:QUANTIDADE_DE_DESTAQUES],
        promocoes=[] if filtrando else sorted(filtrar_promocao(todos, True), key=lambda jogo: jogo["desconto"], reverse=True),
        melhores_avaliacoes=[] if filtrando else [
            jogo for jogo in ordenar_jogos(todos, "rate") if jogo["avaliacoes"] > 0
        ][:5],
    )


@app.route("/jogo/<int:jogo_id>")
def detalhes(jogo_id):
    jogo = buscar_jogo_por_id(jogo_id)
    if jogo is None:
        abort(404)
    na_biblioteca = g.usuario is not None and jogo_id in ids_na_biblioteca(g.usuario["id"])
    return render_template(
        "detalhes.html",
        jogo=jogo,
        na_biblioteca=na_biblioteca,
        avaliacoes=avaliacoes_com_autor(jogo_id),
        minha_avaliacao=buscar_avaliacao(jogo_id, g.usuario["id"]) if g.usuario else None,
    )


# /--------------------Route de avaliações--------------------\

@app.route("/jogo/<int:jogo_id>/avaliar", methods=["POST"])
@login_obrigatorio
def avaliar_jogo(jogo_id):
    jogo = buscar_jogo_por_id(jogo_id)
    nota = request.form.get("nota")
    erros = validar_avaliacao(g.usuario, jogo, nota)
    if not erros:
        _, atualizada = registrar_avaliacao(
            jogo_id, g.usuario["id"], nota
        )
        if atualizada:
            flash(
                f"Sua avaliação de {jogo['titulo']} foi atualizada.",
                "sucesso"
            )
        else:
            flash(
                f"Sua avaliação de {jogo['titulo']} foi publicada.",
                "sucesso"
            )
    for erro in erros:
        flash(erro, "erro")
    if jogo is None:
        return redirect(url_for("homepage"))
    return redirect(
        url_for("detalhes", jogo_id=jogo_id, _anchor="avaliacoes")
    )



@app.route("/admin/jogos/novo", methods=["GET", "POST"])
@admin_obrigatorio
def novo_jogo():
    jogo = {"desconto": 0}
    if request.method == "POST":
        jogo = ler_jogo(request.form)
        erros = validar_jogo(jogo)
        if not erros:
            try:
                novo = salvar_no_catalogo(jogo)
            except JogoJaCadastrado:
                erros.append("Já existe um jogo com esse título e ano no catálogo.")
            else:
                flash(f"{novo['titulo']} foi adicionado ao catálogo.", "sucesso")
                return redirect(url_for("detalhes", jogo_id=novo["id"]))

        for erro in erros:
            flash(erro, "erro")

    return render_template("novo_jogo.html", jogo=jogo)


@app.route("/admin/jogos/<int:jogo_id>/editar", methods=["GET", "POST"])
@admin_obrigatorio
def editar_jogo(jogo_id):
    jogo = buscar_jogo_por_id(jogo_id)
    if jogo is None:
        abort(404)

    if request.method == "POST":
        dados = ler_jogo(request.form)
        erros = validar_jogo(dados)
        if not erros:
            try:
                atualizar_no_catalogo(jogo_id, dados)
            except JogoJaCadastrado:
                erros.append("Já existe um jogo com esse título e ano no catálogo.")
            else:
                flash(f"{dados['titulo']} foi atualizado.", "sucesso")
                return redirect(url_for("detalhes", jogo_id=jogo_id))

        for erro in erros:
            flash(erro, "erro")
        jogo = {**jogo, **dados}

    return render_template("editar_jogo.html", jogo=jogo)


@app.route("/admin/jogos/<int:jogo_id>/excluir", methods=["POST"])
@admin_obrigatorio
def excluir_jogo(jogo_id):
    """Exclui um jogo do catálogo, das bibliotecas e das avaliações (#126, #127 e #129)."""
    jogo = buscar_jogo_por_id(jogo_id)
    if jogo is None:
        flash("Não foi possível excluir: esse jogo não está mais no catálogo.", "erro")
        return redirect(url_for("homepage"))
    remover_do_catalogo(jogo_id)
    remover_das_bibliotecas(jogo_id)

    # Remove as avaliações de um jogo excluído do catálogo.
    remover_avaliacoes_do_jogo(jogo_id) 
    
    flash(f"{jogo['titulo']} foi excluído do catálogo.", "sucesso")
    return redirect(url_for("homepage"))


# /-------------------------Routes do carrinho (loja)-------------------------\ 

@app.route("/carrinho/adicionar/<int:jogo_id>", methods=["POST"])
def adicionar_ao_carrinho(jogo_id):
    destino = destino_seguro(request.form.get("next"), url_for("homepage"))
    jogo = buscar_jogo_por_id(jogo_id)
    if jogo is None:
        flash("Esse jogo não está mais no catálogo.", "erro")
    elif adicionar_jogo(jogo_id):
        flash(f"{jogo['titulo']} foi adicionado ao carrinho.", "sucesso")
    else:
        flash(f"{jogo['titulo']} já está no seu carrinho.", "info")
    return redirect(destino)


@app.route("/carrinho/remover/<int:jogo_id>", methods=["POST"])
def remover_do_carrinho(jogo_id):
    remover_jogo(jogo_id)
    padrao = url_for("homepage") + "#loja"
    return redirect(destino_seguro(request.form.get("next"), padrao))


@app.route("/carrinho/esvaziar", methods=["POST"])
def esvaziar_carrinho():
    esvaziar()
    padrao = url_for("homepage") + "#loja"
    return redirect(destino_seguro(request.form.get("next"), padrao))


@app.route("/comprar", methods=["POST"])
def comprar():
    if app.config.get("LOJA_EXIGE_LOGIN", True) and g.usuario is None:
        flash("Entre na sua conta para finalizar a compra.", "erro")
        return redirect(url_for("login"))

    itens = listar_itens()
    if not itens:
        flash("Seu carrinho está vazio.", "erro")
        return redirect(url_for("homepage"))
  
    esvaziar()
    flash("Compra realizada com sucesso!", "compra")
    return redirect(url_for("homepage"))


# /-------------------------Route da biblioteca-------------------------\ 

@app.route("/biblioteca")
@login_obrigatorio
def biblioteca():
    return render_template("biblioteca.html", jogos=carregar_biblioteca(g.usuario["id"]))


@app.route("/biblioteca/adicionar/<int:jogo_id>", methods=["POST"])
@login_obrigatorio
def adicionar_a_biblioteca(jogo_id):
    """Inclui um jogo na biblioteca do usuário logado (#120 e #121)."""
    destino = destino_seguro(request.form.get("next"), url_for("biblioteca"))
    jogo = buscar_jogo_por_id(jogo_id)
    if jogo is None:
        flash("Esse jogo não está mais no catálogo.", "erro")
    elif salvar_na_biblioteca(g.usuario["id"], jogo_id):
        flash(f"{jogo['titulo']} foi adicionado à sua biblioteca.", "sucesso")
    else:
        flash(f"{jogo['titulo']} já está na sua biblioteca.", "info")
    return redirect(destino)


# /-------------------------Routes de autenticação-------------------------\ 

@app.route("/login", methods=["GET", "POST"])
def login():
    if g.usuario is not None:
        return redirect(url_for("homepage"))

    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")

        if not email or not senha:
            flash("Preencha o e-mail e a senha.", "erro")
        else:
            usuario = verificar_credenciais(email, senha)
            if usuario is not None:
                iniciar_sessao(usuario)
                flash(f"Bem-vindo(a), {usuario['nome']}!", "sucesso")
                return redirect(url_for("homepage"))
            flash("E-mail ou senha incorretos.", "erro")

    return render_template("login.html", email=email)


# /-------------------------Formulário de cadastro-------------------------\ 

@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if g.usuario is not None:
        return redirect(url_for("homepage"))

    nome = email = ""
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")
        confirmacao = request.form.get("confirmacao", "")

        erros = validar_cadastro(nome, email, senha, confirmacao)
        if not erros:
            try:
                cadastrar_usuario(nome, email, senha)
            except EmailJaCadastrado:
                erros.append("Este e-mail já está cadastrado.")
            else:
                flash("Cadastro realizado! Entre com seu e-mail e senha.", "sucesso")
                return redirect(url_for("login"))

        for erro in erros:
            flash(erro, "erro")

    return render_template("cadastro.html", nome=nome, email=email)


# /-------------------------Route de encerramento de sessão com redirecionamento-------------------------\ 

@app.route("/logout", methods=["POST"])
def logout():
    encerrar_sessao()
    flash("Você saiu da sua conta.", "sucesso")
    return redirect(url_for("homepage"))
