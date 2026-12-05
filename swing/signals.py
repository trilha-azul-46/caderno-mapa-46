"""Constantes das regras e leitura do mercado (BOVA11 x média de 200 dias)."""
from . import indicators as ind

MIN_PREGOES = 201
RSI_PULLBACK = 10
ATR_STOP = 2
ALVO_EM_R = 2
SALTO_SUSPEITO = 0.30


def market_status(bova_quotes):
    if not bova_quotes or len(bova_quotes) < 200:
        return {"ok": None, "close": None, "sma200": None,
                "text": "Sem dados suficientes do BOVA11 para avaliar o mercado."}
    closes = [q.close for q in bova_quotes]
    c, m = closes[-1], ind.sma(closes, 200)
    ok = c > m
    return {"ok": ok, "close": round(c, 2), "sma200": round(m, 2),
            "text": ("BOVA11 acima da média de 200 dias: mercado em tendência de alta." if ok else
                     "BOVA11 abaixo da média de 200 dias: mercado fraco, mais cuidado com compras.")}
