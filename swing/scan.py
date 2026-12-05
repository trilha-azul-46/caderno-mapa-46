"""Varredura do dia SEM capital: devolve só o que vem do mercado (preço, ATR, RSI...).

Quantidade, stop e alvo em reais são calculados na página, no celular, com o
capital que só você sabe. Assim o capital nunca vai para o GitHub.
"""
from . import indicators as ind
from . import universe
from .signals import MIN_PREGOES, RSI_PULLBACK, SALTO_SUSPEITO, market_status


def classify(ticker, quotes, ref_date):
    """Devolve (status, nota, dados). `dados` só existe quando status == 'sinal'."""
    if quotes[-1].date != ref_date:
        return "sem_pregao", "Sem negociação no último pregão.", None
    if len(quotes) < MIN_PREGOES:
        return "dados_insuficientes", f"Só {len(quotes)} pregões de histórico.", None

    closes = [q.close for q in quotes]
    highs = [q.high for q in quotes]
    lows = [q.low for q in quotes]

    window = closes[-260:]
    if any(abs(window[i] / window[i - 1] - 1) > SALTO_SUSPEITO for i in range(1, len(window))):
        return ("verificar_desdobramento",
                "Salto de preço acima de 30% em um dia. Pode ser desdobramento ou grupamento; "
                "confira antes de confiar nas médias.", None)

    close = closes[-1]
    sma50, sma200 = ind.sma(closes, 50), ind.sma(closes, 200)
    rsi2 = ind.rsi(closes, 2)
    atr14 = ind.atr(highs, lows, closes, 14)
    high20 = ind.highest(highs, 20, skip_last=True)

    if not (close > sma200 and sma50 > sma200):
        return "sem_sinal", "Fora de tendência de alta.", None
    if close > high20:
        kind = "rompimento"
    elif rsi2 <= RSI_PULLBACK:
        kind = "pullback"
    else:
        return "sem_sinal", "Em alta, mas sem gatilho hoje.", None

    return "sinal", "", {
        "ticker": ticker, "name": quotes[-1].name, "kind": kind, "date": ref_date,
        "close": round(close, 2), "atr14": round(atr14, 4), "rsi2": round(rsi2, 1),
        "sma50": round(sma50, 2), "sma200": round(sma200, 2), "high20": round(high20, 2),
    }


def scan_day(history, n=40):
    ref_date = max(q[-1].date for q in history.values())
    tickers = universe.top_liquid(history, n=n)
    signals, watch = [], []
    for t in tickers:
        status, note, data = classify(t, history[t], ref_date)
        if status == "sinal":
            signals.append(data)
        elif status != "sem_sinal":
            watch.append({"ticker": t, "status": status, "note": note})
    signals.sort(key=lambda s: (s["kind"], s["ticker"]))
    return {
        "date": ref_date,
        "market": market_status(history.get("BOVA11")),
        "signals": signals,
        "watch": watch,
        "analyzed": len(tickers),
        "universe": tickers,
    }
