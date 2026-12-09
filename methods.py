"""Одномерный поиск. В истории каждого шага границы указаны после сравнения."""
from math import ceil, isfinite, nextafter, sqrt


RHO = (sqrt(5) - 1) / 2


def initial_values(f, a, b, eps, budget):
    if a >= b or (eps is None) == (budget is None):
        raise ValueError("Нужен отрезок и один критерий остановки")
    if (eps is not None and eps <= 0) or (budget is not None and budget < 3):
        raise ValueError("Недопустимая точность или бюджет")
    return {a: f(a), b: f(b)}


def value(f, cache, x):
    if x not in cache:
        cache[x] = f(x)
    return cache[x]


def ready(a, b, eps):
    return eps is not None and b - a <= 2 * eps


def fits(cache, budget, c, d):
    if budget is None:
        return True
    needed = len(cache) + 1  # Еще один вызов для середины отрезка.
    if c not in cache:
        needed += 1
    if d != c and d not in cache:
        needed += 1
    return needed <= budget


def compare(f, cache, history, a, b, c, d):
    fc = value(f, cache, c)
    fd = value(f, cache, d)
    if fc <= fd:
        b = d
    else:
        a = c
    history.append(dict(a=a, b=b, c=c, d=d, fc=fc, fd=fd))
    return a, b


def finish(f, cache, history, a, b, reason):
    x = a + (b - a) / 2
    fx = value(f, cache, x)
    return dict(x=x, fx=fx, a=a, b=b, iterations=len(history),
                nf=len(cache), reason=reason, history=history)


def grid(f, a, b, eps=None, budget=None):
    if eps is not None and eps <= 0:
        raise ValueError("Точность должна быть положительной")
    if eps is not None:
        n = max(1, ceil((b - a) / eps))
    elif budget is not None:
        n = budget - 2
    else:
        raise ValueError("Задайте точность или бюджет")
    # В точной арифметике L <= 2h. Один дополнительный отрезок при
    # предельном h защищает сравнение длины от округления узлов.
    if eps is not None and (b-a)/n >= eps:
        n += 1
    if eps is not None and n + 2 > 100_000:
        return None, n + 1
    cache = initial_values(f, a, b, eps, budget)
    history = []
    if ready(a, b, eps):
        return finish(f, cache, history, a, b, "точность")
    def node(i):
        return b if i == n else a + (b-a) * i / n
    i = 0
    best_value = value(f, cache, a)
    for j in range(1, n + 1):
        candidate = value(f, cache, node(j))
        if candidate < best_value:
            best_value = candidate
            i = j
    start, end = a, b
    a, b = node(max(0, i-1)), node(min(n, i+1))
    history.append(dict(a=a, b=b, start=start, end=end, segments=n, best=i))
    if budget is not None:
        return finish(f, cache, history, a, b, "бюджет")
    if ready(a, b, eps):
        return finish(f, cache, history, a, b, "точность")
    return finish(f, cache, history, a, b, "округление")


def dichotomy(f, a, b, eps=None, budget=None, delta=None):
    cache = initial_values(f, a, b, eps, budget)
    history = []
    if delta is None:
        delta = eps / 2 if eps is not None else (b - a) * 1e-9
    if delta <= 0:
        raise ValueError("Смещение должно быть положительным")
    while not ready(a, b, eps):
        mid = a + (b-a)/2
        c, d = mid-delta, mid+delta
        if not a < c < d < b:
            return finish(f, cache, history, a, b, "округление" if c == d or mid in (a,b) else "предел шага")
        if not fits(cache, budget, c, d):
            return finish(f, cache, history, a, b, "бюджет")
        a, b = compare(f, cache, history, a, b, c, d)
    return finish(f, cache, history, a, b, "точность")


def golden(f, a, b, eps=None, budget=None):
    cache = initial_values(f, a, b, eps, budget)
    history = []
    c, d = b-RHO*(b-a), a+RHO*(b-a)
    while not ready(a, b, eps):
        if not a < c < d < b:
            return finish(f, cache, history, a, b, "округление")
        if not fits(cache, budget, c, d):
            return finish(f, cache, history, a, b, "бюджет")
        a, b = compare(f, cache, history, a, b, c, d)
        if b == d:
            c, d = b-RHO*(b-a), c
        else:
            c, d = d, a+RHO*(b-a)
    return finish(f, cache, history, a, b, "точность")


ETA = 1e-5


def fibonacci(f, a, b, eps=None, budget=None):
    cache = initial_values(f, a, b, eps, budget)
    history = []
    if ready(a, b, eps):
        return finish(f, cache, history, a, b, "точность")
    if budget is not None and budget < 5:
        return finish(f, cache, history, a, b, "бюджет")
    fib = [0, 1, 1, 2]
    if eps is not None:
        target = (1 + ETA) * (b - a) / (2 * eps)
        while fib[-1] < target:
            fib.append(fib[-1] + fib[-2])
    else:
        for _ in range(3, budget - 2):
            fib.append(fib[-1] + fib[-2])
    m = len(fib)-1
    c = a + (b-a)*(fib[m-2]/fib[m])
    d = a + (b-a)*(fib[m-1]/fib[m])
    while m > 3 and not ready(a, b, eps):
        if not a < c < d < b:
            return finish(f, cache, history, a, b, "округление")
        if not fits(cache, budget, c, d):
            return finish(f, cache, history, a, b, "бюджет")
        a, b = compare(f, cache, history, a, b, c, d)
        left = b == d
        m -= 1
        if left:
            d = c
            c = d if m == 3 else a + (b-a)*(fib[m-2]/fib[m])
        else:
            c = d
            d = c if m == 3 else a + (b-a)*(fib[m-1]/fib[m])
    if not ready(a, b, eps):
        d = max(nextafter(c, b), c + ETA*(b-a)/2)
        if not a < c < d < b:
            return finish(f, cache, history, a, b, "округление")
        if not fits(cache, budget, c, d):
            return finish(f, cache, history, a, b, "бюджет")
        a, b = compare(f, cache, history, a, b, c, d)
    if ready(a, b, eps):
        return finish(f, cache, history, a, b, "точность")
    if budget is not None:
        return finish(f, cache, history, a, b, "бюджет")
    return finish(f, cache, history, a, b, "округление")


def brent(f, a, b, eps):
    cache = initial_values(f, a, b, eps, None)
    history = []
    x = w = v = a + (1-RHO)*(b-a)
    fx = fw = fv = value(f, cache, x)
    previous_span = 0.
    last_step = 0.
    while not ready(a, b, eps):
        mid = a + (b-a)/2
        candidate = None
        if len({x,w,v}) == 3:
            slope = (fw-fx)/(w-x)
            quad = ((fv-fw)/(v-w)-slope)/(v-x)
            if quad > 0:
                vertex = x + ((w-x)-slope/quad)/2
                if (isfinite(vertex) and a + eps/4 < vertex < b-eps/4
                        and abs(vertex-x) < abs(previous_span)/2
                        and vertex not in cache and abs(vertex-x) >= eps/4):
                    candidate = vertex
        if candidate is None:
            previous_span = (b if x < mid else a) - x
            step = (1-RHO)*previous_span
            u = x + (1 if step > 0 else -1)*max(abs(step), eps/4)
            kind = "золотой"
        else:
            previous_span = last_step
            u, kind = candidate, "парабола"
        if not a < u < b or u == x:
            return finish(f, cache, history, a, b, "округление")
        last_step = u-x
        fu = value(f, cache, u)
        old_x, old_fx = x, fx
        if fu < fx or (fu == fx and u < x):
            if u < x:
                b = x
            else:
                a = x
            v, fv = w, fw
            w, fw = x, fx
            x, fx = u, fu
        else:
            if u < x:
                a = u
            else:
                b = u
            if fu <= fw or w == x:
                v, fv = w, fw
                w, fw = u, fu
            elif fu <= fv or v in (x,w):
                v, fv = u, fu
        history.append(dict(a=a, b=b, x=old_x, u=u, fx=old_fx, fu=fu, kind=kind))
    return finish(f, cache, history, a, b, "точность")
