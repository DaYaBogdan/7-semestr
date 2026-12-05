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
        Рисует кривые безразличия для пары критериев key_x, key_y
        в точности в стиле Solution.displayCurvesOfIndiffernce.
        
        Параметры
        ----------
        key_x : str — имя критерия по оси X (например 'k1')
        key_y : str — имя критерия по оси Y (например 'k2')
        """
        mx, my = self.models[key_x], self.models[key_y]
        k1 = np.array(mx['k_vals'], dtype=float)
        k2 = np.array(my['k_vals'], dtype=float)
        u1 = np.array(mx['U_vals'], dtype=float)
        u2 = np.array(my['U_vals'], dtype=float)

        fig, ax = plt.subplots(figsize=(10, 8))

        # --- Сетка критериального пространства ---
        for val_k1 in k1:
            ax.axvline(x=val_k1, color='gray', linestyle='--', alpha=0.5, zorder=1)
        for val_k2 in k2:
            ax.axhline(y=val_k2, color='gray', linestyle='--', alpha=0.5, zorder=1)

        # --- Группируем узлы по сумме U ---
        utility_levels = {}
        for i in range(len(k1)):
            for j in range(len(k2)):
                u_total = u1[i] + u2[j]
                utility_levels.setdefault(u_total, []).append((k1[i], k2[j]))

        sorted_levels = sorted(utility_levels.keys())
        num_levels = len(sorted_levels)

        cmap = plt.cm.tab10 if num_levels <= 10 else plt.cm.tab20
        colors = cmap(np.linspace(0, 1, num_levels))

        point_counter = 1

        # --- Кривые безразличия ---
        for idx, u_val in enumerate(sorted_levels):
            pts = utility_levels[u_val]
            if len(pts) > 1:
                pts_sorted = sorted(pts, key=lambda x: x[0])
                x_vals = [p[0] for p in pts_sorted]
                y_vals = [p[1] for p in pts_sorted]

                color = colors[idx]
                ax.plot(x_vals, y_vals, 'o-', color=color, linewidth=2,
                        markersize=8, zorder=3, label=f'U = {u_val:.0f}')

                for x, y in zip(x_vals, y_vals):
                    ax.annotate(f'$X_{{{point_counter}}}$', (x, y),
                                textcoords="offset points", xytext=(8, 8),
                                ha='center', fontsize=12, fontweight='bold',
                                color=color)
                    point_counter += 1

        # --- Пределы и подписи осей ---
        x_pad = 0.1 * (k1[-1] - k1[0] or 1)
        y_pad = 0.1 * (k2[-1] - k2[0] or 1)
        ax.set_xlim(k1[0] - x_pad, k1[-1] + x_pad)
        ax.set_ylim(k2[0] - y_pad, k2[-1] + y_pad)

        idx_x = key_x[-1]
        idx_y = key_y[-1]
        ax.set_xticks(k1)
        ax.set_xticklabels([f'$k_{{{idx_x}}}^{{{i}}}$' for i in range(len(k1))],
                           fontsize=12)
        ax.set_yticks(k2)
        ax.set_yticklabels([f'$k_{{{idx_y}}}^{{{j}}}$' for j in range(len(k2))],
                           fontsize=12)

        ax.set_xlabel(f'$K_{{{idx_x}}}$ ({mx["name"]})', fontsize=14)
        ax.set_ylabel(f'$K_{{{idx_y}}}$ ({my["name"]})', fontsize=14)
        ax.set_title(f'Кривые безразличия: {key_x} и {key_y}', fontsize=16)

        # --- Стрелки направления роста полезности ---
        ax.annotate('', xy=(k1[-1] + 0.15 * (k1[-1] - k1[0] or 1), k2[0]),
                    xytext=(k1[-1], k2[0]),
                    arrowprops=dict(arrowstyle='->', color='black', lw=2))
        ax.annotate('', xy=(k1[0], k2[-1] + 0.15 * (k2[-1] - k2[0] or 1)),
                    xytext=(k1[0], k2[-1]),
                    arrowprops=dict(arrowstyle='->', color='black', lw=2))

        ax.grid(True, alpha=0.3, zorder=0)
        ax.legend(loc='best', fontsize=12, title="Уровень полезности")

        plt.tight_layout()
        plt.show()