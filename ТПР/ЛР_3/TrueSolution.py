import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from itertools import combinations


class AdditiveUSolver:
    """
    Реализация лабораторной работы №3:
    - Совместное шкалирование (построение U1, U2 по кривым безразличия)
    - Аппроксимация U = a*k + b*k^2
    - Агрегирование U = j*U1 + (1-j)*U2 с вычислением j
    """

    def __init__(self, criteria_data, table, equivalent_pair=None):
        self.criteria_data = criteria_data
        self.table = table
        self.equivalent_pair = equivalent_pair
        self._build_utility_scales()

    # --------------------------------------------------------------
    # Совместное шкалирование U_j(k_j)
    # --------------------------------------------------------------
    def _build_utility_scales(self):
        keys = list(self.criteria_data.keys())
        n_crit = len(keys)
        self.models = {}
        for key in keys:
            data = self.criteria_data[key]
            k_vals = np.array(data['k_vals'], dtype=float)
            if data.get('is_maximized', True):
                order = np.argsort(k_vals)
            else:
                order = np.argsort(-k_vals)
            k_sorted = k_vals[order]
            n = len(k_sorted)
            U_sorted = np.arange(n, dtype=float)
            U_vals = np.empty(n)
            U_vals[order] = U_sorted
            self.models[key] = {
                'k_vals': k_vals,
                'U_vals': U_vals,
                'name': data['name'],
                'is_maximized': data.get('is_maximized', True),
            }

        print("\n" + "=" * 60)
        print("1. СОВМЕСТНОЕ ШКАЛИРОВАНИЕ U_j(k_j)")
        print("=" * 60)
        for key, model in self.models.items():
            print(f"\nКритерий {key} ({model['name']}, "
                  f"{'max' if model['is_maximized'] else 'min'}):")
            print(f"  k: {model['k_vals']}")
            print(f"  U: {model['U_vals']}")

        print("\n  Контроль аддитивности (сумма U_j на уровне h):")
        max_h = min(len(m['k_vals']) for m in self.models.values())
        for h in range(max_h):
            total = sum(
                m['U_vals'][np.argsort(-m['k_vals'] if not m['is_maximized']
                                       else m['k_vals'])[h]]
                for m in self.models.values()
            )
            print(f"    h={h}: sum U_j = {total:.0f}  (ожидается {h*n_crit})")

    # --------------------------------------------------------------
    # Аппроксимация U_j = a*k + b*k^2
    # --------------------------------------------------------------
    def _fit_utilities(self):
        print("\n" + "=" * 60)
        print("2. АППРОКСИМАЦИЯ U_j = a*k + b*k^2")
        print("=" * 60)
        for key, model in self.models.items():
            k_vals = model['k_vals']
            U_vals = model['U_vals']
            A = np.column_stack([k_vals, k_vals ** 2])
            a, b = np.linalg.lstsq(A, U_vals, rcond=None)[0]
            model['a'] = a
            model['b'] = b
            model['func'] = lambda k, a=a, b=b: a * k + b * (k ** 2)
            print(f"U({key}) = {a:.6f} * {key} + {b:.6f} * {key}^2")

    # --------------------------------------------------------------
    # Коэффициент масштабирования j
    # --------------------------------------------------------------
    def _compute_scaling_j(self):
        print("\n" + "=" * 60)
        print("4. КОЭФФИЦИЕНТ МАСШТАБИРОВАНИЯ j")
        print("=" * 60)
        keys = list(self.models.keys())
        if len(keys) == 2:
            k1, k2 = keys
            m1, m2 = self.models[k1], self.models[k2]
            if self.equivalent_pair is not None:
                xa, xb = self.equivalent_pair
            else:
                names = list(self.table.keys())
                sums = {
                    n: sum(
                        self.models[k]['U_vals'][
                            np.argmin(np.abs(self.models[k]['k_vals']
                                             - self.table[n][k]))
                        ]
                        for k in keys
                    )
                    for n in names
                }
                best = min(
                    combinations(names, 2),
                    key=lambda pair: abs(sums[pair[0]] - sums[pair[1]])
                )
                xa, xb = best
            va, vb = self.table[xa], self.table[xb]
            U1_a, U1_b = m1['func'](va[k1]), m1['func'](vb[k1])
            U2_a, U2_b = m2['func'](va[k2]), m2['func'](vb[k2])
            denom = (U1_a - U2_a) - (U1_b - U2_b)
            j = 0.5 if abs(denom) < 1e-12 else (U2_b - U2_a) / denom
            print(f"  Эквивалентные решения: {xa} и {xb}")
            print(f"  j = {j:.4f}")
            self.scaling = {k1: j, k2: 1 - j}
        else:
            n = len(keys)
            self.scaling = {k: 1.0 / n for k in keys}
            print(f"  n = {n} критериев -> равные веса w_j = 1/{n}")

    # --------------------------------------------------------------
    # Главный метод
    # --------------------------------------------------------------
    def solve(self):
        self._fit_utilities()
        self._compute_scaling_j()

        print("\n" + "=" * 60)
        print("5. РАСЧЁТ МНОГОМЕРНОЙ ПОЛЕЗНОСТИ U = Σ w_j * U_j(k_j)")
        print("=" * 60)
        results = {}
        for ent_name, ent_data in self.table.items():
            total_u = 0.0
            details = {}
            for key, model in self.models.items():
                u = model['func'](ent_data[key])
                details[key] = u
                total_u += self.scaling[key] * u
            results[ent_name] = {'U_details': details, 'Total': total_u}
            det = ", ".join(f"U({k})={v:.4f}" for k, v in details.items())
            print(f"{ent_name}: {det} -> U = {total_u:.4f}")

        best = max(results, key=lambda x: results[x]['Total'])
        print(f"\n>>> ЭФФЕКТИВНОЕ РЕШЕНИЕ: {best} "
              f"(U = {results[best]['Total']:.4f})")
        return results

    # ==============================================================
    # КРИВЫЕ БЕЗРАЗЛИЧИЯ — ОДИН-В-ОДИН КАК В Solution
    # ==============================================================
    def plot_indifference_curves(self, key_x, key_y):
        """
        Кривые безразличия для пары критериев.
        
        Оси — дискретные значения k_x и k_y, УПОРЯДОЧЕННЫЕ ПО ВОЗРАСТАНИЮ
        их полезности U_x, U_y (а не по сырым значениям).
        
        В узлах сетки (k_x^i, k_y^j) значение аддитивной функции полезности:
            U = U_x(k_x^i) + U_y(k_y^j)
        Линии безразличия соединяют узлы с одинаковой суммой U.
        
        На график наносятся ТОЛЬКО альтернативы из self.table
        (их значения берутся из таблицы предприятий).
        """
        # Проверка ключей
        for k in (key_x, key_y):
            if k not in self.models:
                raise KeyError(
                    f"Критерий {k!r} не найден. "
                    f"Доступные: {list(self.models.keys())}"
                )
        if key_x == key_y:
            raise ValueError("Нужны два разных критерия.")

        mx, my = self.models[key_x], self.models[key_y]

        # ----------------------------------------------------------
        # 1. Упорядочиваем дискретные значения по возрастанию полезности
        # ----------------------------------------------------------
        # Для каждого критерия: пары (k, U) и сортировка по U (по возрастанию)
        kx_pairs = sorted(zip(mx['k_vals'], mx['U_vals']), key=lambda p: p[1])
        ky_pairs = sorted(zip(my['k_vals'], my['U_vals']), key=lambda p: p[1])

        kx_sorted = np.array([p[0] for p in kx_pairs], dtype=float)
        ky_sorted = np.array([p[0] for p in ky_pairs], dtype=float)
        ux_sorted = np.array([p[1] for p in kx_pairs], dtype=float)
        uy_sorted = np.array([p[1] for p in ky_pairs], dtype=float)

        n_x, n_y = len(kx_sorted), len(ky_sorted)

        # ----------------------------------------------------------
        # 2. Строим узлы критериального пространства и их U = Ux + Uy
        # ----------------------------------------------------------
        utility_levels = {}
        for i in range(n_x):
            for j in range(n_y):
                u_total = ux_sorted[i] + uy_sorted[j]
                utility_levels.setdefault(u_total, []).append(
                    (kx_sorted[i], ky_sorted[j])
                )

        sorted_levels = sorted(utility_levels.keys())

        # ----------------------------------------------------------
        # 3. Рисуем
        # ----------------------------------------------------------
        fig, ax = plt.subplots(figsize=(11, 8))

        # Сетка критериального пространства по упорядоченным значениям
        for v in kx_sorted:
            ax.axvline(v, color='gray', ls='--', alpha=0.45, zorder=1)
        for v in ky_sorted:
            ax.axhline(v, color='gray', ls='--', alpha=0.45, zorder=1)

        # Цвета: чем выше уровень U — тем «теплее»
        cmap = plt.cm.viridis if len(sorted_levels) > 10 else plt.cm.tab10
        colors = cmap(np.linspace(0, 1, len(sorted_levels)))

        point_counter = 1

        # --- Кривые безразличия (соединяем узлы с одинаковым U) ---
        for idx, u_val in enumerate(sorted_levels):
            pts = utility_levels[u_val]
            if len(pts) > 1:
                # Сортируем вдоль оси X — тогда ломаная идёт монотонно
                pts_sorted = sorted(pts, key=lambda p: p[0])
                xs = [p[0] for p in pts_sorted]
                ys = [p[1] for p in pts_sorted]

                color = colors[idx]
                ax.plot(xs, ys, 'o-', color=color, lw=2, ms=7, zorder=3,
                        label=f'U = {u_val:.0f}')

                # Подписи точек безразличия (необязательно, но наглядно)
                for x, y in zip(xs, ys):
                    ax.annotate(f'$X_{{{point_counter}}}$', (x, y),
                                textcoords="offset points", xytext=(7, 7),
                                ha='center', fontsize=9, fontweight='bold',
                                color=color)
                    point_counter += 1

        # ----------------------------------------------------------
        # 4. Альтернативы из таблицы (только их значения!)
        # ----------------------------------------------------------
        for name, data in self.table.items():
            if key_x not in data or key_y not in data:
                continue
            xv, yv = data[key_x], data[key_y]

            # Находим ближайший узел сетки (для визуальной привязки)
            cx = min(kx_sorted, key=lambda v: abs(v - xv))
            cy = min(ky_sorted, key=lambda v: abs(v - yv))

            ax.scatter(cx, cy, color='red', s=160, zorder=5,
                       edgecolors='black', linewidth=1.8,
                       label='Альтернативы' if name == list(self.table)[0] else "")
            ax.annotate(
                f"{name}\n({xv:g}; {yv:g})",
                (cx, cy),
                textcoords="offset points", xytext=(0, -24),
                ha='center', fontsize=9, fontweight='bold',
                color='darkred',
                bbox=dict(boxstyle='round,pad=0.2', fc='white',
                          ec='darkred', alpha=0.85)
            )

        # ----------------------------------------------------------
        # 5. Оформление осей
        # ----------------------------------------------------------
        x_pad = 0.1 * (kx_sorted[-1] - kx_sorted[0] or 1)
        y_pad = 0.1 * (ky_sorted[-1] - ky_sorted[0] or 1)
        ax.set_xlim(kx_sorted[0] - x_pad, kx_sorted[-1] + x_pad)
        ax.set_ylim(ky_sorted[0] - y_pad, ky_sorted[-1] + y_pad)

        # Подписи: k1^0, k1^1, ... в порядке возрастания полезности
        idx_x = key_x[-1]
        idx_y = key_y[-1]
        ax.set_xticks(kx_sorted)
        ax.set_xticklabels([f'$k_{{{idx_x}}}^{{{i}}}$' for i in range(n_x)],
                           fontsize=11)
        ax.set_yticks(ky_sorted)
        ax.set_yticklabels([f'$k_{{{idx_y}}}^{{{j}}}$' for j in range(n_y)],
                           fontsize=11)

        ax.set_xlabel(f'$K_{{{idx_x}}}$ ({mx["name"]})', fontsize=13)
        ax.set_ylabel(f'$K_{{{idx_y}}}$ ({my["name"]})', fontsize=13)
        ax.set_title(
            f'Кривые безразличия: {key_x} и {key_y}\n'
            f'(оси упорядочены по возрастанию полезности)',
            fontsize=14
        )

        # Стрелки — направление роста полезности
        ax.annotate('', xy=(kx_sorted[-1] + 0.15 * (kx_sorted[-1] - kx_sorted[0] or 1),
                            ky_sorted[0]),
                    xytext=(kx_sorted[-1], ky_sorted[0]),
                    arrowprops=dict(arrowstyle='->', color='black', lw=2))
        ax.annotate('', xy=(kx_sorted[0],
                            ky_sorted[-1] + 0.15 * (ky_sorted[-1] - ky_sorted[0] or 1)),
                    xytext=(kx_sorted[0], ky_sorted[-1]),
                    arrowprops=dict(arrowstyle='->', color='black', lw=2))

        ax.grid(True, alpha=0.3, zorder=0)
        ax.legend(loc='best', fontsize=10, title="Уровень полезности")

        plt.tight_layout()
        plt.show()

    def plot_utility_curves(self, keys=None):
        """
        Рисует аппроксимирующие кривые полезности U_j(k_j) для критериев.
        
        Параметры
        ----------
        keys : list[str] | None
            Список критериев для отрисовки. Если None — рисуются все.
        
        Каждый график в стиле Solution.polinom():
        - красные точки = дискретные U (совместное шкалирование)
        - синяя линия   = аппроксимация U = a*k + b*k^2
        """
        # Проверяем, что аппроксимация уже выполнена
        if not all('a' in m and 'b' in m for m in self.models.values()):
            self._fit_utilities()

        if keys is None:
            keys = list(self.models.keys())

        # Проверка ключей с понятной ошибкой
        for k in keys:
            if k not in self.models:
                raise KeyError(
                    f"Критерий {k!r} не найден. "
                    f"Доступные: {list(self.models.keys())}"
                )

        n = len(keys)
        # Раскладка: до 3-х в ряд, иначе в несколько рядов
        ncols = min(3, n)
        nrows = (n + ncols - 1) // ncols

        fig, axes = plt.subplots(nrows, ncols,
                                 figsize=(6 * ncols, 5 * nrows))
        # Приводим axes к плоскому списку
        if n == 1:
            axes = [axes]
        else:
            axes = np.array(axes).reshape(-1)

        # Цвета линий для разных критериев (как в Solution: разные)
        line_colors = ['blue', 'orange', 'green', 'purple', 'brown']

        for ax, key in zip(axes, keys):
            m = self.models[key]
            k_vals = np.array(m['k_vals'], dtype=float)
            U_vals = np.array(m['U_vals'], dtype=float)
            a, b = m['a'], m['b']

            # Плотная сетка для гладкой линии
            # (расширяем чуть-чуть за пределы точек, чтобы видеть форму)
            lo, hi = k_vals.min(), k_vals.max()
            pad = 0.05 * (hi - lo or 1)
            k_dense = np.linspace(lo - pad, hi + pad, 200)
            u_dense = a * k_dense + b * k_dense ** 2

            color = line_colors[keys.index(key) % len(line_colors)]

            # Точки — дискретные оценки
            ax.scatter(k_vals, U_vals, color='red', s=70, zorder=3,
                       edgecolors='black', linewidth=0.8,
                       label='Дискретные оценки U (совм. шкалирование)')

            # Линия — аппроксимация
            ax.plot(k_dense, u_dense, color=color, linewidth=2,
                    label=f'U = {a:.4f}·k + {b:.4f}·k²')

            # Оформление
            ax.set_xlabel(f'{key} ({m["name"]})', fontsize=12)
            ax.set_ylabel(f'U({key})', fontsize=12)
            ax.set_title(f'Аппроксимация U({key}) — {m["name"]}',
                         fontsize=13)
            ax.grid(True, alpha=0.3)
            ax.legend(fontsize=9, loc='best')

        # Скрываем пустые оси, если критериев меньше, чем ячеек
        for ax in axes[n:]:
            ax.set_visible(False)

        plt.tight_layout()
        plt.show()