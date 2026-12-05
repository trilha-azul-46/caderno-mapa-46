"""Universo: as N ações mais líquidas (volume financeiro médio dos últimos pregões)."""


def top_liquid(history, n=40, window=60, exclude=("BOVA11",)):
    ranked = []
    for t, qs in history.items():
        if t in exclude or not qs or qs[-1].bdi != "02":
            continue
        last = qs[-window:]
        ranked.append((sum(q.volume for q in last) / len(last), t))
    ranked.sort(key=lambda x: (-x[0], x[1]))
    return [t for _, t in ranked[:n]]
