"""
app.py — Site PromosBlack
--------------------------
Site simples em Flask que:
  1) Exige login (usuário fixo: Promosblack / senha: 123) — ver aviso de
     segurança no README antes de publicar isso na internet de verdade.
  2) Mostra um painel com as ofertas encontradas pelo scraper.py, que reusa
     a lógica do script original de Amazon + WhatsApp que você enviou.
  3) Permite adicionar ASINs, re-buscar ofertas e gerar o texto pronto para
     postar no WhatsApp (com botão de copiar).

Para rodar:
    pip install flask
    python app.py
Depois acesse http://localhost:5000
"""

import os
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, jsonify

import scraper

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "chave-de-desenvolvimento-troque-depois")

# ---------------------------------------------------------------------------
# Login fixo, conforme pedido: usuário "Promosblack" / senha "123".
# Isso é só para prototipagem local — veja o README para trocar por algo seguro
# antes de colocar o site no ar publicamente.
# ---------------------------------------------------------------------------
USUARIO_VALIDO = os.environ.get("SITE_USER", "Promosblack")
SENHA_VALIDA = os.environ.get("SITE_PASS", "123")

# ASINs monitorados (os mesmos do script original, editável pela tela)
ASINS_PADRAO = ["B09B2CZJ3Q", "B08N5WRWNW", "B0C78N82R7"]


def login_obrigatorio(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not session.get("logado"):
            return redirect(url_for("login", proximo=request.path))
        return view_func(*args, **kwargs)
    return wrapper


@app.route("/", methods=["GET"])
def raiz():
    if session.get("logado"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    erro = None
    if request.method == "POST":
        usuario = request.form.get("usuario", "")
        senha = request.form.get("senha", "")
        if usuario == USUARIO_VALIDO and senha == SENHA_VALIDA:
            session["logado"] = True
            session["usuario"] = usuario
            destino = request.args.get("proximo") or url_for("dashboard")
            return redirect(destino)
        erro = "Usuário ou senha incorretos."
    return render_template("login.html", erro=erro)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_obrigatorio
def dashboard():
    asins = session.get("asins", ASINS_PADRAO)
    ofertas, credenciais_ok = scraper.buscar_ofertas(asins)
    return render_template(
        "dashboard.html",
        ofertas=ofertas,
        asins=asins,
        credenciais_ok=credenciais_ok,
        desconto_minimo=scraper.DESCONTO_MINIMO_PERCENTUAL,
        usuario=session.get("usuario"),
    )


@app.route("/api/asins", methods=["POST"])
@login_obrigatorio
def atualizar_asins():
    """Recebe uma lista de ASINs (um por linha) vinda do formulário do dashboard."""
    bruto = request.form.get("asins", "")
    lista = [linha.strip() for linha in bruto.splitlines() if linha.strip()]
    session["asins"] = lista or ASINS_PADRAO
    return redirect(url_for("dashboard"))


@app.route("/api/whatsapp/<asin>", methods=["POST"])
@login_obrigatorio
def gerar_post_whatsapp(asin):
    """Gera (e opcionalmente envia) o texto formatado para o WhatsApp de um ASIN específico."""
    produto = next(
        (p for p in scraper.buscar_ofertas(session.get("asins", ASINS_PADRAO))[0] if p["asin"] == asin),
        None,
    )
    if not produto:
        return jsonify({"ok": False, "erro": "Produto não encontrado na lista atual."}), 404

    texto = scraper.formatar_post_whatsapp(produto)

    enviar = request.args.get("enviar") == "1"
    if enviar:
        ok, msg = scraper.enviar_para_whatsapp(texto, produto.get("imagem_url"))
        return jsonify({"ok": ok, "mensagem": msg, "texto": texto})

    return jsonify({"ok": True, "texto": texto})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
