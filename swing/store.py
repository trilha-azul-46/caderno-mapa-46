"""Cache do histórico (arquivo compactado, fora do repositório público).

Guarda só o mercado à vista (ações e ETFs). Formato: CSV dentro de .gz.
"""
import csv
import gzip
import os

from .b3 import Quote

CAMPOS = ["date", "ticker", "bdi", "market", "name", "open", "high", "low", "close", "trades", "volume"]


def save(path, quotes):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(CAMPOS)
        for q in sorted(quotes, key=lambda x: (x.date, x.ticker)):
            w.writerow([q.date, q.ticker, q.bdi, q.market, q.name, q.open, q.high, q.low, q.close, q.trades, q.volume])
    os.replace(tmp, path)


def load(path):
    if not os.path.exists(path):
        return []
    quotes = []
    try:
        with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                quotes.append(Quote(
                    date=row["date"], ticker=row["ticker"], bdi=row["bdi"], market=row["market"], name=row["name"],
                    open=float(row["open"]), high=float(row["high"]), low=float(row["low"]), close=float(row["close"]),
                    trades=int(row["trades"]), volume=float(row["volume"]),
                ))
    except (OSError, EOFError, KeyError, ValueError):
        return []  # cache corrompido: o programa refaz o histórico do zero
    return quotes
