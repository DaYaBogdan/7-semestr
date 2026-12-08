# pareto.py
from __future__ import annotations
from typing import Iterable


class Solution:
    """Одна альтернатива с вектором критериев (все максимизируются)."""

    def __init__(self, fs: list, i: int):
        self.f_i = {f"f{k + 1}": v for k, v in enumerate(fs)}
        self.index = i
        self.values = tuple(fs)

    def relation(self, xj: "Solution") -> str:
        relation = "~"
        for key, value in self.f_i.items():
            if value == xj.f_i[key]:
                continue
            if value > xj.f_i[key] and relation != "<":
                relation = ">"
            elif value < xj.f_i[key] and relation != ">":
                relation = "<"
            else:
                return "⋝"
        return relation

    def dominates(self, xj: "Solution") -> bool:
        return self.relation(xj) == ">"

    def __repr__(self) -> str:
        return f"x{self.index}{self.values}"


class ParetoSet:
    """Множество Парето по соглашениям relation:
       '>' доминирует, '<' доминируется, '⋝' несравнимы, '~' эквивалентны."""

    def __init__(self, solutions: Iterable[Solution]):
        self.solutions = list(solutions)
        self._pareto: list[Solution] = []

    def compute(self) -> list[Solution]:
        # 1) недоминируемые: нет xj, который доминирует xi
        pareto = []
        for xi in self.solutions:
            dominated = any(
                xj.dominates(xi)
                for xj in self.solutions
                if xj is not xi
            )
            if not dominated:
                pareto.append(xi)

        # 2) убрать эквивалентные дубликаты (relation == "~")
        unique = []
        for xi in pareto:
            if not any(xi.relation(xj) == "~" for xj in unique):
                unique.append(xi)

        self._pareto = unique
        return unique

    @property
    def pareto(self) -> list[Solution]:
        if not self._pareto:
            self.compute()
        return self._pareto

    def dominated(self) -> list[Solution]:
        ids = {id(s) for s in self.pareto}
        return [s for s in self.solutions if id(s) not in ids]
    
# pareto.py (продолжение)

def compute_pareto(solutions: Iterable[Solution]) -> list[Solution]:
    """Только вычисление множества Парето."""
    return ParetoSet(solutions).compute()


def print_pareto(pareto: list[Solution],
                 all_solutions: Iterable[Solution] | None = None) -> None:
    """Только вывод результата в консоль."""
    print("Множество Парето:")
    for s in pareto:
        print(f"  x{s.index} = {s.values}")

    if all_solutions is not None:
        pareto_ids = {id(s) for s in pareto}
        dominated = [s for s in all_solutions if id(s) not in pareto_ids]
        print("\nДоминируемые:")
        for s in dominated:
            print(f"  x{s.index} = {s.values}")
        print(f"\nВсего альтернатив: {len(list(all_solutions))}, "
              f"в Парето: {len(pareto)}")


def plot_pareto(pareto: list[Solution],
                all_solutions: Iterable[Solution] | None = None,
                title: str = "Множество Парето") -> None:
    """Только отрисовка (2 критерия)."""
    import matplotlib.pyplot as plt

    all_solutions = list(all_solutions) if all_solutions is not None else list(pareto)
    pareto_ids = {id(s) for s in pareto}

    xs_dom = [s.values[0] for s in all_solutions if id(s) not in pareto_ids]
    ys_dom = [s.values[1] for s in all_solutions if id(s) not in pareto_ids]
    xs_par = [s.values[0] for s in pareto]
    ys_par = [s.values[1] for s in pareto]

    plt.figure(figsize=(7, 5))
    if xs_dom:
        plt.scatter(xs_dom, ys_dom, c="lightgray", label="доминируемые", zorder=1)
    plt.scatter(xs_par, ys_par, c="crimson", label="Парето", zorder=2)

    for s in all_solutions:
        plt.annotate(f"x{s.index}", s.values, textcoords="offset points",
                     xytext=(5, 5), fontsize=9)

    order = sorted(pareto, key=lambda s: s.values[0])
    plt.plot([s.values[0] for s in order], [s.values[1] for s in order],
             "r--", linewidth=1, zorder=1)

    plt.xlabel("f1")
    plt.ylabel("f2")
    plt.title(title)
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.show()
    
def extreme_points(pareto: list[Solution]) -> tuple[Solution, Solution]:
    """Возвращает (P1, P2):
       P1 — max f1 (при равенстве — max f2), координаты (f1_max, f2_1);
       P2 — max f2 (при равенстве — max f1), координаты (f1_2, f2_max)."""
    if not pareto:
        raise ValueError("Пустое множество Парето")

    def key_f1(s):  # сортировка по f1, затем по f2
        return (s.values[0], s.values[1])

    def key_f2(s):
        return (s.values[1], s.values[0])

    p1 = max(pareto, key=key_f1)   # (f1_max, f2_1)
    p2 = max(pareto, key=key_f2)   # (f1_2, f2_max)
    return p1, p2


def print_extreme_points(pareto: list[Solution]) -> None:
    p1, p2 = extreme_points(pareto)
    f1_max, f2_1 = p1.values
    f1_2, f2_max = p2.values
    print("Крайние точки Парето-границы:")
    print(f"  P1 = x{p1.index} = ({f1_max}, {f2_1})  ->  (f1^max, f2^1)")
    print(f"  P2 = x{p2.index} = ({f1_2}, {f2_max})  ->  (f1^2, f2^max)")

def sort_by_f2_desc(solutions: list[Solution]) -> list[Solution]:
    """Убывание f2; при равенстве f2 — убывание f1 (детерминизм)."""
    return sorted(solutions, key=lambda s: (s.values[1], s.values[0]), reverse=True)


def sort_by_f1_desc(solutions: list[Solution]) -> list[Solution]:
    """Убывание f1; при равенстве f1 — убывание f2."""
    return sorted(solutions, key=lambda s: (s.values[0], s.values[1]), reverse=True)


def build_ordered_vectors(pareto: list[Solution]):
    """Возвращает PX1 (по f2) и PX2 (по f1)."""
    px1 = sort_by_f2_desc(pareto)   # начинается с f2^max
    px2 = sort_by_f1_desc(pareto)   # начинается с f1^max
    return px1, px2


def print_ordered(name: str, vec: list[Solution]) -> None:
    print(f"{name}: " + " -> ".join(f"x{s.index}{s.values}" for s in vec))
    
def slice_between(vec: list[Solution], a: Solution, b: Solution) -> list[Solution]:
    """Часть упорядоченного вектора от a до b включительно (по позициям)."""
    ia, ib = vec.index(a), vec.index(b)
    lo, hi = sorted((ia, ib))
    return vec[lo:hi + 1]

#--------------------------------------------------------------------------------------

from dataclasses import dataclass


@dataclass
class StepResult:
    ok: bool
    reason: str
    current: Solution | None
    next: Solution | None


def can_step_px1(cur: Solution, nxt: Solution,
                 delta2_max: float, delta1_min: float = 0.0) -> StepResult:
    """Проверка перехода cur -> nxt в PX1: уступка по f2, приращение по f1."""
    f1c, f2c = cur.values
    f1n, f2n = nxt.values

    if not (f2n < f2c):
        return StepResult(False, f"нет уступки по f2: {f2n} !< {f2c}", cur, nxt)
    if not (f1n > f1c):
        return StepResult(False, f"нет приращения по f1: {f1n} !> {f1c}", cur, nxt)

    concession = f2c - f2n
    gain = f1n - f1c
    if concession > delta2_max:
        return StepResult(False,
                          f"уступка по f2 {concession} > лимита {delta2_max}", cur, nxt)
    if gain < delta1_min:
        return StepResult(False,
                          f"приращение по f1 {gain} < минимума {delta1_min}", cur, nxt)

    return StepResult(True, f"ok: Δf2=-{concession}, Δf1=+{gain}", cur, nxt)


def can_step_px2(cur: Solution, nxt: Solution,
                 delta1_max: float, delta2_min: float = 0.0) -> StepResult:
    """Проверка перехода cur -> nxt в PX2: уступка по f1, приращение по f2."""
    f1c, f2c = cur.values
    f1n, f2n = nxt.values

    if not (f1n < f1c):
        return StepResult(False, f"нет уступки по f1: {f1n} !< {f1c}", cur, nxt)
    if not (f2n > f2c):
        return StepResult(False, f"нет приращения по f2: {f2n} !> {f2c}", cur, nxt)

    concession = f1c - f1n
    gain = f2n - f2c
    if concession > delta1_max:
        return StepResult(False,
                          f"уступка по f1 {concession} > лимита {delta1_max}", cur, nxt)
    if gain < delta2_min:
        return StepResult(False,
                          f"приращение по f2 {gain} < минимума {delta2_min}", cur, nxt)

    return StepResult(True, f"ok: Δf1=-{concession}, Δf2=+{gain}", cur, nxt)

def walk_px1(vec: list[Solution], start_idx: int,
             delta2_max: float, delta1_min: float = 0.0,
             max_steps: int | None = None, verbose: bool = True) -> list[Solution]:
    """Идём по PX1 (вниз по f2) с уступками по f2, пока можно.
       Возвращает пройденный путь (включая стартовую точку)."""
    if not (0 <= start_idx < len(vec)):
        raise IndexError("start_idx вне диапазона")
    path = [vec[start_idx]]
    cur = vec[start_idx]
    steps = 0

    while True:
        if max_steps is not None and steps >= max_steps:
            if verbose: print(f"Стоп: достигнут max_steps={max_steps}")
            break

        k = vec.index(cur)
        if k + 1 >= len(vec):
            if verbose: print("Стоп: достигнут конец вектора PX1")
            break

        nxt = vec[k + 1]
        res = can_step_px1(cur, nxt, delta2_max, delta1_min)
        if verbose:
            status = "OK " if res.ok else "STOP"
            print(f"[{status}] x{cur.index} -> x{nxt.index}: {res.reason}")

        if not res.ok:
            break

        path.append(nxt)
        cur = nxt
        steps += 1

    return path


def walk_px2(vec: list[Solution], start_idx: int,
             delta1_max: float, delta2_min: float = 0.0,
             max_steps: int | None = None, verbose: bool = True) -> list[Solution]:
    """Идём по PX2 (вниз по f1) с уступками по f1, пока можно."""
    if not (0 <= start_idx < len(vec)):
        raise IndexError("start_idx вне диапазона")
    path = [vec[start_idx]]
    cur = vec[start_idx]
    steps = 0

    while True:
        if max_steps is not None and steps >= max_steps:
            if verbose: print(f"Стоп: достигнут max_steps={max_steps}")
            break

        k = vec.index(cur)
        if k + 1 >= len(vec):
            if verbose: print("Стоп: достигнут конец вектора PX2")
            break

        nxt = vec[k + 1]
        res = can_step_px2(cur, nxt, delta1_max, delta2_min)
        if verbose:
            status = "OK " if res.ok else "STOP"
            print(f"[{status}] x{cur.index} -> x{nxt.index}: {res.reason}")

        if not res.ok:
            break

        path.append(nxt)
        cur = nxt
        steps += 1

    return path