"""Indicadores: médias, RSI e ATR (Wilder), máxima de N dias."""


def sma(values, n):
    if len(values) < n:
        raise ValueError("poucos dados")
    return sum(values[-n:]) / n


def rsi(closes, n=2):
    if len(closes) < n + 1:
        raise ValueError("poucos dados")
    ch = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    ag = sum(max(c, 0) for c in ch[:n]) / n
    al = sum(max(-c, 0) for c in ch[:n]) / n
    for c in ch[n:]:
        ag = (ag * (n - 1) + max(c, 0)) / n
        al = (al * (n - 1) + max(-c, 0)) / n
    if al == 0:
        return 100.0 if ag > 0 else 50.0
    return 100 - 100 / (1 + ag / al)


def atr(highs, lows, closes, n=14):
    if len(closes) < n + 1:
        raise ValueError("poucos dados")
    tr = [max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
          for i in range(1, len(closes))]
    a = sum(tr[:n]) / n
    for t in tr[n:]:
        a = (a * (n - 1) + t) / n
    return a


def highest(values, n, skip_last=False):
    v = values[:-1] if skip_last else values
    return max(v[-n:])
