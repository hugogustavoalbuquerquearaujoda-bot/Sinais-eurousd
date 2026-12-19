import os, json, requests
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT = os.environ["TELEGRAM_CHAT_ID"]
TZ = ZoneInfo("America/Manaus")
agora = datetime.now(TZ)
hoje = agora.strftime("%Y-%m-%d")

def enviar(texto):
    resp = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT, "text": texto},
    )
    print(resp.status_code, resp.text)

estado = {"data": hoje, "wins": 0, "losses": 0, "pendente": None, "ultimo_candle": ""}
if os.path.exists("estado.json"):
    with open("estado.json") as f:
        estado = json.load(f)
if estado.get("data") != hoje:
    estado = {"data": hoje, "wins": 0, "losses": 0, "pendente": None, "ultimo_candle": ""}

df = yf.download("EURUSD=X", period="5d", interval="5m", progress=False)
if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)
df = df.dropna()

close = df["Close"]
ema9 = close.ewm(span=9, adjust=False).mean()
ema21 = close.ewm(span=21, adjust=False).mean()
delta = close.diff()
gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
rsi = 100 - (100 / (1 + gain / loss))

preco = float(close.iloc[-1])
r = float(rsi.iloc[-1])
candle = str(df.index[-1])

pendente = estado.get("pendente")
if pendente:
    criado = datetime.fromisoformat(pendente["criado"])
    if agora >= criado + timedelta(minutes=4):
        entrada = pendente["entrada"]
        tipo = pendente["tipo"]
        win = preco > entrada if tipo == "COMPRA" else preco < entrada
        if win:
            estado["wins"] += 1
            resultado = "✅ WIN"
        else:
            estado["losses"] += 1
            resultado = "❌ LOSS"
        enviar(
            f"{resultado} - {tipo} EUR/USD\n"
            f"Entrada: {entrada:.5f}\n"
            f"Saída: {preco:.5f}\n\n"
            f"🏆 Placar do dia: {estado['wins']} WIN x {estado['losses']} LOSS"
        )
        estado["pendente"] = None
        pendente = None

cruzou_cima = ema9.iloc[-2] <= ema21.iloc[-2] and ema9.iloc[-1] > ema21.iloc[-1]
cruzou_baixo = ema9.iloc[-2] >= ema21.iloc[-2] and ema9.iloc[-1] < ema21.iloc[-1]

msg = ""
tipo = ""
if cruzou_cima and r < 70:
    tipo = "COMPRA"
    msg = f"🟢 COMPRA EUR/USD\nEntrada: {preco:.5f}\nHorário: {agora.strftime('%H:%M')}\nExpiração: {(agora + timedelta(minutes=5)).strftime('%H:%M')}\nStop: {preco-0.0015:.5f}\nAlvo: {preco+0.0030:.5f}\nRSI: {r:.0f} | M5"
elif cruzou_baixo and r > 30:
    tipo = "VENDA"
    msg = f"🔴 VENDA EUR/USD\nEntrada: {preco:.5f}\nHorário: {agora.strftime('%H:%M')}\nExpiração: {(agora + timedelta(minutes=5)).strftime('%H:%M')}\nStop: {preco+0.0015:.5f}\nAlvo: {preco-0.0030:.5f}\nRSI: {r:.0f} | M5"

if msg and not pendente and estado.get("ultimo_candle") != candle:
    enviar(msg)
    estado["pendente"] = {"tipo": tipo, "entrada": preco, "criado": agora.isoformat()}
    estado["ultimo_candle"] = candle
    print("Sinal enviado")
else:
    print(f"Sem sinal. Preco {preco:.5f} RSI {r:.0f}")

with open("estado.json", "w") as f:
    json.dump(estado, f)
