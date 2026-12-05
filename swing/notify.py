"""Alerta no celular via ntfy.sh (serviço gratuito, sem conta).

Só é usado se existir a variável NTFY_TOPIC (um nome secreto que você escolhe).
A mensagem não leva capital nem valores seus: só quais ações deram sinal.
"""
import urllib.request

KIND_PT = {"pullback": "pullback (recuo)", "rompimento": "rompimento"}


def build_message(new_signals):
    nomes = ", ".join(f"{s['ticker']} ({KIND_PT.get(s['kind'], s['kind'])})" for s in new_signals[:6])
    extra = "" if len(new_signals) <= 6 else f" e mais {len(new_signals) - 6}"
    titulo = "Novo sinal" if len(new_signals) == 1 else f"{len(new_signals)} novos sinais"
    corpo = f"{nomes}{extra}. Regras cumpridas, não é garantia de lucro."
    return titulo, corpo


def send_ntfy(topic, title, body, click_url=None, timeout=30):
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}", data=body.encode("utf-8"), method="POST",
        headers={"Title": _ascii(title), "Priority": "default", "Tags": "chart_with_upwards_trend",
                 **({"Click": click_url} if click_url else {})},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status


def _ascii(text):
    # cabeçalhos HTTP aceitam só ASCII; tira acentos do título
    import unicodedata
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
