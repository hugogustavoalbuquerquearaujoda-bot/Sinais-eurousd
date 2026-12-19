import os, requests
import yfinance as yf
import pandas as pd

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT = os.environ["TELEGRAM_CHAT_ID"]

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
cruzou_cima = ema9.iloc[-2] <= ema21.iloc[-2] and ema9.iloc[-1] > ema21.iloc[-1]
cruzou_baixo = ema9.iloc[-2] >= ema21.iloc[-2] and ema9.iloc[-1] < ema21.iloc[-1]
r = float(rsi.iloc[-1])

msg ="Teste do robo, funcionou"
if cruzou_cima and r < 70:
    msg = f"🟢 COMPRA EUR/USD\nEntrada: {preco:.5f}\nStop: {preco-0.0015:.5f}\nAlvo: {preco+0.0030:.5f}\nRSI: {r:.0f} | M5"
elif cruzou_baixo and r > 30:
    msg = f"🔴 VENDA EUR/USD\nEntrada: {preco:.5f}\nStop: {preco+0.0015:.5f}\nAlvo: {preco-0.0030:.5f}\nRSI: {r:.0f} | M5"

if msg:
    resp= requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                  data={"chat_id": CHAT, "text": msg})
    print("Sinal enviado")
    print(resp.status_code, resp.text)
else:
    print(f"Sem sinal. Preco {preco:.5f} RSI {r:.0f}")
