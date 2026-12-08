# main.py
from Lab_4 import (Solution, compute_pareto, print_pareto, plot_pareto,
                    extreme_points, print_extreme_points,
                    build_ordered_vectors, print_ordered,
                    walk_px1, walk_px2)

data = [
    [3, 2], [5, 6], [5, 3], [8, 4], [6, 2],
    [3, 8], [6, 4], [2, 5], [9, 2], [3, 9],
]
solutions = [Solution(fs, i + 1) for i, fs in enumerate(data)]

# а) Парето
pareto = compute_pareto(solutions)
print_pareto(pareto, solutions)

# б) крайние точки
print()
print_extreme_points(pareto)
p1, p2 = extreme_points(pareto)

# в) упорядоченные векторы
print()
px1, px2 = build_ordered_vectors(pareto)
print_ordered("PX1 (по убыванию f2)", px1)
print_ordered("PX2 (по убыванию f1)", px2)

# г) переходы с уступками
print("\n=== Переход по PX1 (уступка по f2, приращение по f1) ===")
start1 = px1.index(p1)          # стартуем с f2^max? нет — PX1 начинается с f2^max
path1 = walk_px1(px1, 0, delta2_max=3.0, delta1_min=0.0)

print("\n=== Переход по PX2 (уступка по f1, приращение по f2) ===")
path2 = walk_px2(px2, 0, delta1_max=3.0, delta2_min=0.0)

# при желании — отрисовать пути
plot_pareto(pareto, solutions, title="Парето + переходы")