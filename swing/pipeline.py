"""Programa diário: atualiza o histórico da B3, varre os sinais e grava docs/data.json.

Uso (o GitHub roda isto sozinho, ver .github/workflows/sinais.yml):
    python -m swing.pipeline

Variáveis opcionais:
    NTFY_TOPIC   nome secreto do canal de alerta no celular (ntfy.sh)
    APP_URL      endereço da página, para o toque no alerta abrir o app
"""
import json
import os
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone

from . import b3, notify, scan, store
from .download import DownloadError, fetch_zip

CACHE_FILE = os.path.join(".cache", "historico.csv.gz")
DATA_FILE = os.path.join("docs", "data.json")
MIN_BOVA_DIAS = 215       # pregões do BOVA11 necessários para a média de 200 dias
MAX_BURACO_DIAS = 25      # cache mais velho que isso: refaz do zero
DIAS_GUARDADOS = 430      # janela de histórico mantida no cache


class PipelineError(Exception):
    pass


def hoje_brasilia():
    return datetime.now(timezone(timedelta(hours=-3))).date()


def _merge(store_dict, quotes):
    for q in quotes:
        store_dict[(q.date, q.ticker)] = q


def _bova_dias(quotes_dict):
    return sum(1 for (_, t) in quotes_dict if t == "BOVA11")


def bootstrap(today, workdir, fetch, log):
    """Monta o histórico do zero: arquivo anual do ano passado e do atual."""
    result = {}
    for year in (today.year - 1, today.year):
        name = f"COTAHIST_A{year}.ZIP"
        log(f"Baixando {name} ...")
        path = fetch(name, workdir)
        if path is not None:
            _merge(result, b3.read_file(path))
            os.remove(path)
            continue
        log(f"{name} indisponível.")
        if year == today.year:
            # plano B: arquivos mensais do ano atual
            for month in range(1, today.month + 1):
                mname = f"COTAHIST_M{month:02d}{year}.ZIP"
                mpath = fetch(mname, workdir)
                if mpath is None:
                    log(f"  {mname} indisponível.")
                    continue
                _merge(result, b3.read_file(mpath))
                os.remove(mpath)
    return result


def update_daily(result, today, workdir, fetch, log):
    """Acrescenta os pregões que faltam, um arquivo por dia."""
    last = date.fromisoformat(max(d for (d, _) in result))
    d = last + timedelta(days=1)
    novos = 0
    while d <= today:
        if d.weekday() < 5:
            name = f"COTAHIST_D{d:%d%m%Y}.ZIP"
            path = fetch(name, workdir)
            if path is not None:
                _merge(result, b3.read_file(path))
                os.remove(path)
                novos += 1
                log(f"  {name} ok")
        d += timedelta(days=1)
    return novos


def carregar_historico(today, cache_file=CACHE_FILE, fetch=fetch_zip, log=print):
    """Devolve (history, origem). history = {codigo: [Quote, ...]} em ordem de data."""
    result = {}
    _merge(result, store.load(cache_file))
    origem = "cache"
    precisa_refazer = (
        not result
        or _bova_dias(result) < MIN_BOVA_DIAS
        or (today - date.fromisoformat(max(d for (d, _) in result))).days > MAX_BURACO_DIAS
    )
    with tempfile.TemporaryDirectory() as workdir:
        if precisa_refazer:
            log("Histórico ausente ou velho: montando do zero.")
            result = bootstrap(today, workdir, fetch, log)
            origem = "arquivos anuais"
            if not result:
                raise PipelineError("Não consegui baixar nenhum arquivo da B3.")
        novos = update_daily(result, today, workdir, fetch, log)
        log(f"Pregões novos baixados: {novos}")

    corte = (today - timedelta(days=DIAS_GUARDADOS)).isoformat()
    result = {k: q for k, q in result.items() if k[0] >= corte}
    if _bova_dias(result) < MIN_BOVA_DIAS:
        raise PipelineError(
            f"Histórico insuficiente: BOVA11 com {_bova_dias(result)} pregões (precisa de {MIN_BOVA_DIAS}).")
    store.save(cache_file, result.values())
    return b3.build_history(result.values()), origem


def marcar_novos(resultado, anterior):
    """Marca como novo o sinal que não estava na lista do pregão anterior."""
    antes = {(s["ticker"], s["kind"]) for s in (anterior or {}).get("signals", [])}
    for s in resultado["signals"]:
        s["is_new"] = (s["ticker"], s["kind"]) not in antes


def main(today=None, cache_file=CACHE_FILE, data_file=DATA_FILE, fetch=fetch_zip, log=print, env=None):
    env = os.environ if env is None else env
    today = today or hoje_brasilia()
    history, origem = carregar_historico(today, cache_file, fetch, log)
    resultado = scan.scan_day(history)

    anterior = None
    if os.path.exists(data_file):
        try:
            with open(data_file, encoding="utf-8") as f:
                anterior = json.load(f)
        except (OSError, ValueError):
            anterior = None
    if anterior and anterior.get("date") == resultado["date"]:
        log(f"Sem pregão novo (último: {resultado['date']}). Nada a publicar.")
        return resultado, False

    marcar_novos(resultado, anterior)
    resultado["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    resultado["history_source"] = origem
    resultado["disclaimer"] = ("Sinais seguem regras fixas e não garantem lucro. "
                               "Isto não é recomendação de investimento.")
    os.makedirs(os.path.dirname(data_file) or ".", exist_ok=True)
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=1)
    log(f"Pregão {resultado['date']}: {len(resultado['signals'])} sinais, "
        f"{len(resultado['watch'])} para conferir.")

    novos = [s for s in resultado["signals"] if s["is_new"]]
    topic = env.get("NTFY_TOPIC", "").strip()
    if novos and topic:
        titulo, corpo = notify.build_message(novos)
        try:
            notify.send_ntfy(topic, titulo, corpo, click_url=env.get("APP_URL") or None)
            log("Alerta enviado.")
        except Exception as e:  # alerta falhar não pode derrubar o resto
            log(f"Aviso: não consegui enviar o alerta ({e}).")
    return resultado, True


if __name__ == "__main__":
    try:
        main()
    except (PipelineError, DownloadError) as e:
        print(f"ERRO: {e}", file=sys.stderr)
        sys.exit(1)
