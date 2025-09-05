import os

from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import sqlite3
import dotenv
dotenv.load_dotenv('.env')

def db_connect():
    conn = sqlite3.connect("financas.db")
    cursor = conn.cursor()
    return cursor, conn
def db_close(cursor, conn):
    cursor.close()
    conn.close()

# Função que  async que responde ao comando /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Olá! Eu sou seu bot de gastos.\n"
        "Envie no formato:\n"
        "`valor local [C]`\n\n"
        "Comandos disponíveis:\n"
        "/gastos -> exibir todos os gastos do mês\n"
        "/total -> exibir o total gasto em todo período de tempo\n"
        "/debito -> total de gastos no débito no mês\n"
        "/credito -> total de gastos no crédito no mês\n"
        "/fixo valor -> fixar um valor que será gasto por mês",
        parse_mode="Markdown"
    )

# Função que responde a qualquer mensagem de texto
async def gerir(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mensagem = update.message.text.split()
    data_sqlite = update.message.date.strftime("%Y-%m-%d %H:%M:%S")

    try:
        valor = float(mensagem[0])  # garante que é número
    except:
        await update.message.reply_text("Formato inválido! Use: `valor local [C]`", parse_mode="Markdown")
        return

    # Se a última palavra for 'C', é crédito
    if mensagem[-1].upper() == "C":
        tipo = "credito"
        onde = " ".join(mensagem[1:-1])  # tudo entre valor e 'C'
    else:
        tipo = "debito"
        onde = " ".join(mensagem[1:])

    # Salvar no banco
    cursor, conn = db_connect()
    cursor.execute("INSERT INTO gastos (valor, tipo, onde, data) VALUES (?, ?, ?, ?)",
                   (valor, tipo, onde, data_sqlite))
    conn.commit()
    db_close(cursor, conn)

    await update.message.reply_text("Gasto salvo com sucesso!")

async def total(update: Update, context: ContextTypes.DEFAULT_TYPE):
    total_gasto = 0.0
    debito = 0.0
    credito = 0.0

    cursor, conn = db_connect()
    cursor.execute("SELECT valor, tipo FROM gastos")
    tuplas = cursor.fetchall()

    for gasto in tuplas:
        valor, tipo = gasto
        total_gasto += valor
        if tipo == "credito":
            credito += valor
        else:
            debito += valor

    db_close(cursor, conn)

    await update.message.reply_text(
        f"O total gasto foi: R$ {total_gasto:.2f}\n"
        f"Sendo R$ {debito:.2f} no débito e R$ {credito:.2f} no crédito"
    )


async def gastos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data_sqlite = update.message.date.strftime("%Y-%m-%d %H:%M:%S")
    cursor, conn = db_connect()
    cursor.execute("""SELECT valor, data, tipo 
                      FROM gastos 
                      WHERE strftime('%Y-%m', data) = strftime('%Y-%m', ?)
                   """, (data_sqlite,))
    resultados = cursor.fetchall()
    db_close(cursor, conn)
    if not resultados:
        await update.message.reply_text("Nenhum gasto registrado neste mês.")
        return
    resposta = "Gastos do mês:\n"
    for valor, onde, data, tipo in resultados:
        resposta += f"- {valor} em {onde} ({tipo}) [{data}]\n"
    await update.message.reply_text(resposta)


async def debito(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Data da mensagem em UTC
    data_sqlite = update.message.date.strftime("%Y-%m-%d %H:%M:%S")

    cursor, conn = db_connect()

    cursor.execute("""
                   SELECT SUM(valor)
                   FROM gastos
                   WHERE strftime('%Y-%m', data) = strftime('%Y-%m', ?)
                     AND tipo = 'debito'
                   """, (data_sqlite,))

    resultado = cursor.fetchone()[0]  # pega o valor da tupla
    db_close(cursor, conn)

    if resultado is None:
        resultado = 0.0

    await update.message.reply_text(f"💸 Total de gastos no débito deste mês: R$ {resultado:.2f}")

async def credito(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Data da mensagem em UTC
    data_sqlite = update.message.date.strftime("%Y-%m-%d %H:%M:%S")

    cursor, conn = db_connect()

    cursor.execute("""
                   SELECT SUM(valor)
                   FROM gastos
                   WHERE strftime('%Y-%m', data) = strftime('%Y-%m', ?)
                     AND tipo = 'credito'
                   """, (data_sqlite,))

    resultado = cursor.fetchone()[0]  # pega o valor da tupla
    db_close(cursor, conn)

    if resultado is None:
        resultado = 0.0

    await update.message.reply_text(f"💸 Total de gastos no crédito deste mês: R$ {resultado:.2f}")



if __name__ == "__main__":
    # Substitua pelo seu token do BotFather
    token = os.getenv('TOKEN')
    # Cria a aplicação do bot
    app = ApplicationBuilder().token(token).build()
    # Comando /start
    app.add_handler(CommandHandler("start", start))
    #Comando /total
    app.add_handler(CommandHandler("total", total))
    # Comando /gastos
    app.add_handler(CommandHandler("gastos", gastos))
    # Comando /debito
    app.add_handler(CommandHandler("debito", debito))
    # Comando /credito
    app.add_handler(CommandHandler("credito", credito))
    # Resposta a mensagens de texto
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, gerir))
    print("Bot rodando...")
    app.run_polling()
