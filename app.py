import os
import random

from decimal import Decimal
from flask import Flask, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv

from helpers import (
    primeira_letra_maiuscula, val_display,
    db_execute_many,
    db_query, db_execute,
    crypto_history_format_day,
    index_crypto_func,
    login_required, apology,
    non_verified_required,
    val_nome, val_senha,
    val_email, usd,
    enviar_email)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

app.jinja_env.filters["usd"] = usd
app.jinja_env.filters["primeira_letra_maiuscula"] = primeira_letra_maiuscula

app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

cryptos = ["bitcoin", "tether", "ethereum", "solana", "cardano", "xrp", "dogecoin"]

@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/register", methods=["GET", "POST"])
def register():

    if session.get("id_usuario"):
        return redirect("/")

    if request.method == "GET":
        return render_template("register.html")

    email = request.form.get("email", "").strip().lower()
    usuario = request.form.get("usuario", "").strip().lower()
    senha = request.form.get("senha")
    confirmacao = request.form.get("confirmacao")
    nome_display = request.form.get("nome_display", "").strip() or usuario

    if not email:
        return render_template("register.html", mensagem="digite um email", usuario=usuario, nome_display=nome_display, email=email)
    if not usuario:
        return render_template("register.html", mensagem="digite um nome de usuário", usuario=usuario, nome_display=nome_display, email=email)
    if not senha:
        return render_template("register.html", mensagem="digite uma senha", usuario=usuario, nome_display=nome_display, email=email)

    erro_senha = val_senha(senha)
    if erro_senha:
        return render_template("register.html", mensagem=erro_senha, usuario=usuario, nome_display=nome_display, email=email)
    erro_display = val_display(nome_display)
    if erro_display:
        return render_template("register.html", mensagem=erro_display, usuario=usuario, nome_display=nome_display, email=email)
    erro_usuario = val_nome(usuario)
    if erro_usuario:
        return render_template("register.html", mensagem=erro_usuario, usuario=usuario, nome_display=nome_display, email=email)
    erro_email = val_email(email)
    if erro_email:
        return render_template("register.html", mensagem=erro_email, usuario=usuario, nome_display=nome_display, email=email)

    if confirmacao != senha:
        return render_template("register.html", mensagem="as senhas não conferem", usuario=usuario, nome_display=nome_display, email=email)

    rows_nome = db_query("SELECT nm_usuario FROM T_USUARIO WHERE nm_usuario = %s", usuario)
    if rows_nome is None:
        return render_template("register.html", mensagem="erro ao acessar o banco de dados", usuario=usuario, nome_display=nome_display, email=email)
    if len(rows_nome):
        return render_template("register.html", mensagem="o usuário já existe", usuario=usuario, nome_display=nome_display, email=email)

    rows_email = db_query("SELECT ds_email FROM T_USUARIO WHERE ds_email = %s", email)
    if rows_email is None:
        return render_template("register.html", mensagem="erro ao acessar o banco de dados", usuario=usuario, nome_display=nome_display, email=email)
    if len(rows_email):
        return render_template("register.html", mensagem="o email já está em uso", usuario=usuario, nome_display=nome_display, email=email)

    hash = generate_password_hash(senha)

    if not db_execute("INSERT INTO T_USUARIO (nm_display, nm_usuario, ds_email, cd_hash) VALUES (%s, %s, %s, %s)", nome_display, usuario, email, hash):
        return render_template("register.html", mensagem="erro ao cadastrar usuário", usuario=usuario, nome_display=nome_display, email=email)

    rows = db_query("SELECT id_usuario, nm_usuario, nm_display, ds_email, st_email_verificado, ds_foto_perfil FROM T_USUARIO WHERE nm_usuario = %s AND ds_email = %s", usuario, email)
    if rows is None:
        return render_template("register.html", mensagem="erro ao acessar o banco de dados", usuario=usuario, nome_display=nome_display, email=email)

    session["id_usuario"] = rows[0]["id_usuario"]
    session["nm_usuario"] = rows[0]["nm_usuario"]
    session["nm_display"] = rows[0]["nm_display"]
    session["ds_email"] = rows[0]["ds_email"]
    session["st_email_verificado"] = bool(rows[0]["st_email_verificado"])
    session["ds_foto_perfil"] = rows[0]["ds_foto_perfil"]
    return redirect("/")


@app.route("/login", methods=["GET", "POST"])
def login():

    if session.get("id_usuario"):
        return redirect("/")

    if request.method == "GET":
        return render_template("login.html")

    usuario_email = request.form.get("usuario", "").strip().lower()
    senha = request.form.get("senha")

    if not usuario_email:
        return render_template("login.html", mensagem="favor prover um usuário", usuario=usuario_email)

    if not senha:
        return render_template("login.html", mensagem="favor prover uma senha", usuario=usuario_email)

    variavel = "nm_usuario" if "@" not in usuario_email else "ds_email"

    rows = db_query(f"SELECT id_usuario, nm_usuario, nm_display, ds_email, st_email_verificado, cd_hash, ds_foto_perfil FROM T_USUARIO WHERE {variavel} = %s", usuario_email)
    if rows is None:
        return render_template("login.html", mensagem="erro ao acessar o banco de dados", usuario=usuario_email)

    if len(rows) != 1 or not check_password_hash(rows[0]["cd_hash"], senha):
        return render_template("login.html", mensagem="usuário e/ou senha inválido(s)", usuario=usuario_email)

    session["id_usuario"] = rows[0]["id_usuario"]
    session["nm_usuario"] = rows[0]["nm_usuario"]
    session["nm_display"] = rows[0]["nm_display"]
    session["ds_email"] = rows[0]["ds_email"]
    session["st_email_verificado"] = bool(rows[0]["st_email_verificado"])
    session["ds_foto_perfil"] = rows[0]["ds_foto_perfil"]
    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/change/password")
def change_password():
    return render_template("todo.html")

@app.route("/change/display")
def change_display():
    return render_template("todo.html")

@app.route("/change/picture")
def change_picture():
    return render_template("todo.html")

@app.route("/delete")
def delete_account():
    return render_template("todo.html")


@app.route("/options")
@login_required
def options():
    return render_template("options.html", display=session["nm_display"], usuario=session["nm_usuario"], email=session["ds_email"], verificado=session["st_email_verificado"], foto=session["ds_foto_perfil"])


@app.route("/verify", methods=["GET", "POST"])
@login_required
@non_verified_required
def verify():

    if request.method == "GET":

        row = db_query(
            """SELECT
                cd_codigo,
                (EXTRACT(DAY FROM (dt_expiracao - CURRENT_TIMESTAMP)) * 1440 +
                 EXTRACT(HOUR FROM (dt_expiracao - CURRENT_TIMESTAMP)) * 60 +
                 EXTRACT(MINUTE FROM (dt_expiracao - CURRENT_TIMESTAMP)) +
                 EXTRACT(SECOND FROM (dt_expiracao - CURRENT_TIMESTAMP)) / 60) AS minutos_restantes,
                (EXTRACT(DAY FROM (CURRENT_TIMESTAMP - dt_ultimo_envio)) * 1440 +
                 EXTRACT(HOUR FROM (CURRENT_TIMESTAMP - dt_ultimo_envio)) * 60 +
                 EXTRACT(MINUTE FROM (CURRENT_TIMESTAMP - dt_ultimo_envio)) +
                 EXTRACT(SECOND FROM (CURRENT_TIMESTAMP - dt_ultimo_envio)) / 60) AS minutos_desde_envio
            FROM T_CODIGO_EMAIL
            WHERE id_usuario = %s
              AND tp_codigo = 'E'
              AND dt_expiracao > CURRENT_TIMESTAMP
            ORDER BY dt_expiracao DESC
            FETCH FIRST 1 ROWS ONLY""", session["id_usuario"])

        enviar = False

        if row and float(row[0]["minutos_restantes"]) > 5:

            codigo = row[0]["cd_codigo"]

            if float(row[0]["minutos_desde_envio"]) >= 2:
                enviar = True

        else:

            codigo = str(random.randint(1000, 9999))

            if not db_execute_many([
                (
                    "DELETE FROM T_CODIGO_EMAIL WHERE id_usuario = %s AND tp_codigo = 'E'",
                    (session["id_usuario"],)
                ),
                (
                    "INSERT INTO T_CODIGO_EMAIL (id_usuario, cd_codigo, tp_codigo, dt_expiracao, dt_ultimo_envio) VALUES (%s, %s, 'E', CURRENT_TIMESTAMP + INTERVAL '15' MINUTE, CURRENT_TIMESTAMP)",
                    (session["id_usuario"], codigo)
                )]):
                return apology("erro ao acessar banco de dados")

            enviar = True

        if enviar:

            try:
                enviar_email(
                    session["ds_email"],
                    "[CRYPTO.CHECK] Verificação email",
                    f"""
                    <p>Olá, {session["nm_display"]}</p>
                    <p>Obrigado por usar crypto.check</p>
                    <p>Seu código de verificação é: {codigo}</p>
                    <p>Este código é válido por 15 minutos</p>
                    """
                )
            except Exception:
                return apology("não foi possível enviar email de verificação")

            if not db_execute("UPDATE T_CODIGO_EMAIL SET dt_ultimo_envio = CURRENT_TIMESTAMP WHERE id_usuario = %s AND tp_codigo = 'E'", session["id_usuario"]):
                return apology("erro ao gerar código de verificação, favor tentar novamente em alguns minutos")

        return render_template("verification.html", mensagem="código enviado por email")

    codigo = request.form.get("codigo")

    row = db_query(
        """SELECT cd_codigo
        FROM T_CODIGO_EMAIL
        WHERE id_usuario = %s
          AND tp_codigo = 'E'
          AND dt_expiracao > CURRENT_TIMESTAMP
        ORDER BY dt_expiracao DESC
        FETCH FIRST 1 ROWS ONLY""", session["id_usuario"])

    if row is None:
        return apology("erro ao acessar banco de dados")

    if not codigo:
        return render_template("verification.html", mensagem="digite o código de verificação enviado para seu email")

    if not row:
        return render_template("verification.html", mensagem="código inválido ou expirado")

    if codigo != str(row[0]["cd_codigo"]):
        return render_template("verification.html", mensagem="código inválido ou expirado")

    if not db_execute_many([
        (
            "UPDATE T_USUARIO SET st_email_verificado = 1 WHERE id_usuario = %s",
            (session["id_usuario"],)
        ),
        (
            "DELETE FROM T_CODIGO_EMAIL WHERE id_usuario = %s AND tp_codigo = 'E'",
            (session["id_usuario"],)
        )]):

        return apology("erro ao acessar o banco de dados")

    session["st_email_verificado"] = True

    return redirect("/options")


@app.route("/")
@login_required
def index():

    rows = db_query("SELECT nm_crypto, SUM(qt_crypto) AS qt_compras FROM T_TRANSACAO WHERE id_usuario = %s GROUP BY nm_crypto HAVING SUM(qt_crypto) > 0", session["id_usuario"])

    if rows is None:
        return apology("erro ao acessar o banco de dados")

    portfolio = []
    total = Decimal("0")
    linha = []
    moeda = "usd"

    for row in rows:
        crypto = row["nm_crypto"]
        linha.append(crypto)

    precos = index_crypto_func(linha=",".join(linha), moeda=moeda) if linha else {}

    if precos is None:
        return apology("não foi possível obter preços")

    for row in rows:

        crypto = row["nm_crypto"]

        if crypto not in precos:
            continue

        preco = Decimal(str(precos[crypto][moeda]))
        qt_compras = Decimal(str(row["qt_compras"]))
        valor_total = preco * qt_compras

        total += valor_total

        portfolio.append({
            "nm_crypto": row["nm_crypto"],
            "qt_compras": qt_compras,
            "preco": preco,
            "valor_total": valor_total
        })

    mensagem = ""

    if not portfolio:
        mensagem = "Você não possui nenhuma compra"

    row_dinheiro = db_query("SELECT qt_dinheiro FROM T_USUARIO WHERE id_usuario = %s", session["id_usuario"])
    if row_dinheiro is None:
        return apology("erro ao acessar o banco de dados")

    dinheiro = Decimal(str(row_dinheiro[0]["qt_dinheiro"]))

    total += dinheiro

    return render_template("index.html", portfolio=portfolio, total=total, dinheiro=dinheiro, mensagem=mensagem)


@app.route("/market")
def market():

    moeda = "usd"
    estoques = []
    precos = index_crypto_func(linha=",".join(cryptos), moeda=moeda)

    if precos is None:
        return apology("não foi possível obter preços")

    for crypto in cryptos:
        if crypto not in precos:
            continue
        estoques.append({
            "nome": crypto,
            "preco": precos[crypto][moeda]
        })

    return render_template("market.html", estoques=estoques)


@app.route("/market/<crypto>")
def pagina_crypto(crypto):

    days = 31

    if crypto not in cryptos:
        return apology("cripto inválida")

    historico = crypto_history_format_day(crypto, dias=days)

    if not historico:
        return apology("não foi possível obter histórico da criptomoeda")

    preco = historico[-1]["preco"]

    precos = [(p["preco"], p["data"]) for p in historico]

    if len(precos) > 0:
        max_preco = max(precos, key=lambda x: x[0])[0]
        min_preco = min(precos, key=lambda x: x[0])[0]
    else:
        max_preco = None
        min_preco = None

    return render_template("crypto.html", days=days, crypto=crypto, preco=preco, historico=historico, max_preco=max_preco, min_preco=min_preco)


@app.route("/buy/<crypto>", methods=["GET", "POST"])
@login_required
def buy(crypto):

    row_usuario = db_query("SELECT qt_dinheiro FROM T_USUARIO WHERE id_usuario = %s", session["id_usuario"])
    if row_usuario is None:
        return apology("erro ao acessar o banco de dados")

    dinheiro = Decimal(str(row_usuario[0]["qt_dinheiro"]))

    if crypto not in cryptos:
        return apology("cripto inválida")

    historico = crypto_history_format_day(crypto)

    if not historico:
        return apology("não foi possível obter o histórico da criptomoeda")

    preco = Decimal(str(historico[-1]["preco"]))

    if request.method == "GET":
        return render_template("buy.html", dinheiro=dinheiro, crypto=crypto, preco=preco)

    quantidade = request.form.get("quantidade")
    if not quantidade:
        return apology("quantidade é obrigatória")

    try:
        quantidade = Decimal(str(quantidade))
        if quantidade <= 0:
            raise ValueError
    except (ValueError, TypeError, Exception):
        return apology("quantidade deve ser um número positivo")

    custo_total = preco * quantidade

    if custo_total > dinheiro:
        return apology("dinheiro insuficiente para esta compra")

    if not db_execute_many([
        (
            "UPDATE T_USUARIO SET qt_dinheiro = qt_dinheiro - %s WHERE id_usuario = %s",
            (custo_total, session["id_usuario"])
        ),
        (
            "INSERT INTO T_TRANSACAO (id_usuario, nm_crypto, qt_crypto, vl_unitario_usd, tp_transacao) VALUES (%s, %s, %s, %s, 'B')",
            (session["id_usuario"], crypto, quantidade, preco)
        )]):

        return apology("erro ao acessar banco de dados")

    return redirect("/")


@app.route("/sell/<crypto>", methods=["GET", "POST"])
@login_required
def sell(crypto):

    if crypto not in cryptos:
        return apology("cripto inválida")

    historico = crypto_history_format_day(crypto)

    if not historico:
        return apology("não foi possível obter o histórico da criptomoeda")

    preco = Decimal(str(historico[-1]["preco"]))

    row = db_query("SELECT SUM(qt_crypto) AS qt_total FROM T_TRANSACAO WHERE id_usuario = %s AND nm_crypto = %s", session["id_usuario"], crypto)
    if row is None:
        return apology("erro ao acessar o banco de dados")

    quantidade_possui = Decimal(str(row[0]["qt_total"])) if row[0]["qt_total"] is not None else Decimal("0")

    if quantidade_possui <= 0:
        return apology("você não possui esta criptomoeda para vender")

    if request.method == "GET":
        return render_template("sell.html", crypto=crypto, preco=preco, quantidade_possui=quantidade_possui)

    quantidade_venda = request.form.get("quantidade_venda")
    if not quantidade_venda:
        return apology("quantidade de venda é obrigatória")

    try:
        quantidade_venda = Decimal(str(quantidade_venda))
        if quantidade_venda <= 0:
            raise ValueError
    except (ValueError, TypeError, Exception):
        return apology("quantidade de venda deve ser um número positivo")

    if quantidade_venda > quantidade_possui:
        return apology("você não possui esta quantidade da criptomoeda para vender")

    valor_total_venda = preco * quantidade_venda
    if not db_execute_many([
        (
            "INSERT INTO T_TRANSACAO (id_usuario, nm_crypto, qt_crypto, vl_unitario_usd, tp_transacao) VALUES (%s, %s, %s, %s, 'S')",
            (session["id_usuario"], crypto, -quantidade_venda, preco)
        ),
        (
            "UPDATE T_USUARIO SET qt_dinheiro = qt_dinheiro + %s WHERE id_usuario = %s",
            (valor_total_venda, session["id_usuario"])
        )]):

        return apology("erro ao acessar o banco de dados")

    return redirect("/")


@app.route("/history")
@login_required
def history():
    transactions = db_query("SELECT nm_crypto, qt_crypto, vl_unitario_usd, tp_transacao, dt_transacao FROM T_TRANSACAO WHERE id_usuario = %s ORDER BY dt_transacao DESC", session["id_usuario"])
    if transactions is None:
        return apology("erro ao acessar o banco de dados")

    return render_template("history.html", transactions=transactions)


@app.route("/about")
def about():
    return render_template("about.html")


if __name__ == "__main__":
    app.run(debug=True)