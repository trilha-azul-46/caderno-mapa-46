"""Leitura dos arquivos COTAHIST da B3 (texto de largura fixa, 245 caracteres por linha)."""
import io
import os
import zipfile
from dataclasses import dataclass

BDI_OK = ("02", "14")  # 02 = ações (lote padrão), 14 = fundos/ETFs


@dataclass
class Quote:
    date: str      # AAAA-MM-DD
    ticker: str
    bdi: str
    market: str
    name: str
    open: float
    high: float
    low: float
    close: float
    trades: int
    volume: float  # financeiro em reais


def _num(s, div=100.0):
    return int(s) / div


def parse_line(line):
    """Devolve Quote para a linha de cotação do mercado à vista, ou None."""
    if len(line) < 188 or not line.startswith("01"):
        return None
    market = line[24:27]
    bdi = line[10:12]
    if market != "010" or bdi not in BDI_OK:
        return None
    d = line[2:10]
    try:
        return Quote(
            date=f"{d[0:4]}-{d[4:6]}-{d[6:8]}", ticker=line[12:24].strip(), bdi=bdi, market=market,
            name=line[27:39].strip(), open=_num(line[56:69]), high=_num(line[69:82]), low=_num(line[82:95]),
            close=_num(line[108:121]), trades=int(line[147:152]), volume=_num(line[170:188]),
        )
    except ValueError:
        return None


def _lines(path):
    if str(path).lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                with z.open(name) as f:
                    for raw in io.TextIOWrapper(f, encoding="latin-1"):
                        yield raw.rstrip("\r\n")
    else:
        with open(path, encoding="latin-1") as f:
            for raw in f:
                yield raw.rstrip("\r\n")


def read_file(path, only=None):
    """Lê um .zip ou .txt do COTAHIST. `only` = conjunto opcional de códigos."""
    out = []
    try:
        for line in _lines(path):
            q = parse_line(line)
            if q and (only is None or q.ticker in only):
                out.append(q)
    except zipfile.BadZipFile:
        return []
    return out


def build_history(quotes):
    hist = {}
    for q in quotes:
        hist.setdefault(q.ticker, []).append(q)
    for v in hist.values():
        v.sort(key=lambda x: x.date)
    return hist
