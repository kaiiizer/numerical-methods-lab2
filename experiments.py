"""Запуск: python experiments.py. Формирует таблицу, историю запусков и графики."""
import csv
import gzip
import json
from pathlib import Path

from plots import figures

from methods import brent, dichotomy, fibonacci, golden, grid

OUT = Path(__file__).resolve().parent
C, R = 0.37, 0.4
FUNCTIONS = {
    "f1": (lambda x: x, -2, -2, -2),
    "f2": (lambda x: -x, 2, 2, -2),
    "f3": (lambda x: (x-C)**2, C, C, 0),
    "f4": (lambda x: abs(x-C), C, C, 0),
    "f5": (lambda x: (x-C)**4, C, C, 0),
    "f6": (lambda x: max(abs(x-C)-R, 0)**2, C-R, C+R, 0),
    "f0": (lambda x: 1, -2, 2, 1),
    "край": (lambda x: (x-2)**2, 2, 2, 0),
    "g": (lambda x: min((x-1.2)**2, (x+.8)**2+.15), 1.2, 1.2, 0),
}
METHODS = {"Сетка": grid, "Дихотомия": dichotomy, "Золотое": golden, "Фибоначчи": fibonacci}
EPS = (1e-2,1e-4,1e-6)


def run(rows, histories, group, fn, method, eps=None, budget=None, a=-2., b=2., A=1., B=0.):
    f, lo, hi, ref = FUNCTIONS[fn]
    if group == "масштаб":
        def target(x):
            return A * f(x) + B
    else:
        target = f
    if method == "Брент":
        result = brent(target, a, b, eps)
    elif budget is None:
        result = METHODS[method](target, a, b, eps=eps)
    else:
        result = METHODS[method](target, a, b, budget=budget)
    row = dict(group=group, fn=fn, method=method, eps=eps, budget=budget, start=a,
               end=b, A=A, B=B, nf=None, iterations=None, a=None, b=None, L=None,
               x=None, fx=None, Ex=None, Ef=None, diff=None, nodes=None, reason=None)
    if isinstance(result, tuple):
        row.update(nodes=result[1], reason="превышен лимит")
    else:
        assert budget is None or result["nf"] <= budget
        length = result["b"]-result["a"]
        assert result["reason"] != "точность" or length <= 2*eps
        row.update(nf=result["nf"], iterations=result["iterations"], a=result["a"], b=result["b"],
                   L=length, x=result["x"], fx=result["fx"], Ex=max(lo-result["x"],result["x"]-hi,0.),
                   Ef=f(result["x"])-ref, diff=result["fx"]-(A*ref+B), reason=result["reason"])
        if group not in ("масштаб","две впадины"):
            assert result["a"] <= hi and result["b"] >= lo
        if result["reason"] == "точность" and group not in ("масштаб","две впадины"):
            assert row["Ex"] <= eps
    rows.append(row)
    histories.append([] if isinstance(result, tuple) else result["history"])


def collect():
    rows, histories = [], []
    for fn in ("f1", "f2", "f3", "f4", "f5", "f6"):
        for eps in EPS:
            for method in METHODS:
                run(rows, histories, "точность",fn,method,eps=eps)
    for fn in ("f0","край"):
        for method in METHODS:
            run(rows, histories, "контроль",fn,method,eps=1e-4)
    for fn in ("f3","f6"):
        for budget in (10,20,40):
            for method in METHODS:
                run(rows, histories, "бюджет",fn,method,budget=budget)
    for a in (-2.,.5):
        for method in METHODS:
            run(rows, histories, "две впадины","g",method,eps=1e-4,a=a)
    for fn in ("f3","f5"):
        for B in (0.,1e16):
            for A in (1e-12,1.,1e12):
                run(rows, histories, "масштаб",fn,"Золотое",eps=1e-6,A=A,B=B)
    for fn in ("f3","f4","f5"):
        for eps in EPS[1:]:
            for method in ("Золотое","Брент"):
                run(rows, histories, "Брент",fn,method,eps=eps)
    return rows, histories


rows, histories = collect()
with (OUT/"results.csv").open("w",newline="",encoding="utf-8-sig") as f:
    w = csv.DictWriter(f,fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
with gzip.open(OUT/"history.json.gz","wt",encoding="utf-8") as f:
    json.dump([{"run":r,"steps":h} for r,h in zip(rows,histories)], f,ensure_ascii=False)
figures(rows, histories, OUT/"plots", FUNCTIONS, METHODS)
print(f"{len(rows)} строк в таблице результатов")
