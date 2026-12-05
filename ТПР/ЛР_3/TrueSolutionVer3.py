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
            # как было — через одну пару
            ...
            return

        # Для 3+ критериев: последовательное агрегирование (иерархия)
        # Шаг 1: агрегируем k1 и k2 -> U12 = j*U1 + (1-j)*U2
        # Шаг 2: агрегируем U12 и k3 -> U = j2*U12 + (1-j2)*U3
        # Для каждого шага нужна своя пара эквивалентных решений.
        # Если задана только одна пара — используем её для первой пары критериев,
        # а веса оставшихся критериев распределяем равномерно.
        k1, k2 = keys[0], keys[1]
        m1, m2 = self.models[k1], self.models[k2]

        if self.equivalent_pair is None:
            # эвристика выбора пары — как было
            ...
        xa, xb = self.equivalent_pair
        va, vb = self.table[xa], self.table[xb]
        U1_a, U1_b = m1['func'](va[k1]), m1['func'](vb[k1])
        U2_a, U2_b = m2['func'](va[k2]), m2['func'](vb[k2])
        denom = (U1_a - U2_a) - (U1_b - U2_b)
        j = 0.5 if abs(denom) < 1e-12 else (U2_b - U2_a) / denom
        j = float(np.clip(j, 0.0, 1.0))

        print(f"  Эквивалентные решения: {xa} и {xb}")
        print(f"  Пара критериев для j: ({k1}, {k2}), j = {j:.4f}")

        # Оставшиеся критерии получают равные доли от (1 - доля пары)
        # Простейший вариант: оставшиеся делят (1-j) поровну
        rest = keys[2:]
        if rest:
            share = (1.0 - j) / len(rest)
            self.scaling = {k1: j, k2: 1.0 - j - share * (len(rest) - 1)}
            for k in rest:
                self.scaling[k] = share
            # нормируем на всякий случай
            s = sum(self.scaling.values())
            self.scaling = {k: v / s for k, v in self.scaling.items()}
            print(f"  Веса: {self.scaling}")
        else:
            self.scaling = {k1: j, k2: 1 - j}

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
        # Проверки
        for k in (key_x, key_y):
            if k not in self.models:
                raise KeyError(f"Критерий {k!r} не найден. Доступные: {list(self.models.keys())}")
        if key_x == key_y:
            raise ValueError("Нужны два разных критерия.")

        mx, my = self.models[key_x], self.models[key_y]
        names = list(self.table.keys())
        
        # 1. Значения критериев для решений
        vals_x = np.array([self.table[n][key_x] for n in names], dtype=float)
        vals_y = np.array([self.table[n][key_y] for n in names], dtype=float)

        # 2. Ранги полезности (0 = худшее, max = лучшее)
        def rank_utility(vals, is_maximized):
            uniq = np.array(sorted(set(vals)), dtype=float)
            ranks = {}
            for v in uniq:
                r = np.searchsorted(uniq, v)
                ranks[v] = r if is_maximized else len(uniq) - 1 - r
            return np.array([ranks[v] for v in vals], dtype=float), uniq, ranks

        Ux, uniq_x, ranks_x = rank_utility(vals_x, mx['is_maximized'])
        Uy, uniq_y, ranks_y = rank_utility(vals_y, my['is_maximized'])
        U_sol = Ux + Uy

        # 3. Оси по возрастанию ПОЛЕЗНОСТИ (худшее внизу, лучшее вверху)
        # Благодаря этому линии безразличия всегда будут идти монотонно (слева-снизу направо-вверх)
        kx_sorted = sorted(uniq_x, key=lambda v: ranks_x[v])
        ky_sorted = sorted(uniq_y, key=lambda v: ranks_y[v])

        fig, ax = plt.subplots(figsize=(12, 9))
        for v in kx_sorted:
            ax.axvline(v, color='gray', ls='--', alpha=0.3, zorder=1)
        for v in ky_sorted:
            ax.axhline(v, color='gray', ls='--', alpha=0.3, zorder=1)

        min_U, max_U = int(min(U_sol)), int(max(U_sol))
        all_levels = list(range(min_U, max_U + 1))
        colors = plt.cm.tab10(np.linspace(0, 1, len(all_levels)))

        # 4. Идеальные линии безразличия
        for idx, u_lvl in enumerate(all_levels):
            color = colors[idx]
            ideal_x, ideal_y = [], []
            
            for kx in kx_sorted:
                for ky in ky_sorted:
                    if ranks_x[kx] + ranks_y[ky] == u_lvl:
                        ideal_x.append(kx)
                        ideal_y.append(ky)

            pts = sorted(set(zip(ideal_x, ideal_y)), key=lambda p: (ranks_x[p[0]], ranks_y[p[1]]))
            
            if len(pts) > 1:
                ix = [p[0] for p in pts]
                iy = [p[1] for p in pts]
                
                # Рисуем сплошную линию без разрывов
                ax.plot(ix, iy, '-', color=color, lw=2, zorder=2, label=f'U = {u_lvl}')
                ax.scatter(ix, iy, s=40, facecolors='none', edgecolors=color,
                           linewidth=1.5, zorder=3)

        # 5. Реальные решения
        for i, name in enumerate(names):
            u_i = int(U_sol[i])
            idx = u_i - min_U
            color = colors[idx]
            ax.scatter(vals_x[i], vals_y[i], s=180, 
                       color=color, edgecolors='black', lw=1.8, zorder=5)
            ax.annotate(
                f"{name}", (vals_x[i], vals_y[i]),
                textcoords="offset points", xytext=(10, 10),
                fontsize=11, fontweight='bold', color='black',
                bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='black', alpha=0.9),
                zorder=6
            )

        # 6. Оси
        x_min, x_max = min(kx_sorted), max(kx_sorted)
        y_min, y_max = min(ky_sorted), max(ky_sorted)
        x_rng = (x_max - x_min) or 1
        y_rng = (y_max - y_min) or 1

        origin_x = x_min - 0.25 * x_rng
        origin_y = y_min - 0.25 * y_rng
        idx_x = key_x[-1]
        idx_y = key_y[-1]

        ax.annotate('', xy=(x_max + 0.10 * x_rng, origin_y),
                    xytext=(origin_x, origin_y),
                    arrowprops=dict(arrowstyle='->', color='black', lw=2))
        ax.text(x_max + 0.12 * x_rng, origin_y, f'$K_{{{idx_x}}}$',
                fontsize=16, fontweight='bold', va='center', ha='left')

        ax.annotate('', xy=(origin_x, y_max + 0.10 * y_rng),
                    xytext=(origin_x, origin_y),
                    arrowprops=dict(arrowstyle='->', color='black', lw=2))
        ax.text(origin_x, y_max + 0.12 * y_rng, f'$K_{{{idx_y}}}$',
                fontsize=16, fontweight='bold', ha='center', va='bottom')

        ax.set_xlim(origin_x - 0.05 * x_rng, x_max + 0.20 * x_rng)
        ax.set_ylim(origin_y - 0.05 * y_rng, y_max + 0.20 * y_rng)

        for spine in ['top', 'right']:
            ax.spines[spine].set_visible(False)
        ax.spines['bottom'].set_position(('data', origin_y))
        ax.spines['left'].set_position(('data', origin_x))
        ax.spines['bottom'].set_color('black')
        ax.spines['left'].set_color('black')

        # Настройка тиков
        ax.set_xticks(kx_sorted)
        # Подписи идут от 0 до N (по возрастанию полезности)
        ax.set_xticklabels([f'$k_{{{idx_x}}}^{{{i}}}$' for i in range(len(kx_sorted))], fontsize=12)
        ax.set_yticks(ky_sorted)
        ax.set_yticklabels([f'$k_{{{idx_y}}}^{{{j}}}$' for j in range(len(ky_sorted))], fontsize=12)

        # # Переворачиваем ось Y, если критерий минимизируется
        # if not my['is_maximized']:
        #     ax.invert_yaxis()

        ax.set_xlabel(f'$K_{{{idx_x}}}$ ({mx["name"]})', fontsize=14)

        ax.set_xlabel(f'$K_{{{idx_x}}}$ ({mx["name"]})', fontsize=14)
        ax.set_ylabel(f'$K_{{{idx_y}}}$ ({my["name"]})', fontsize=14)
        ax.set_title(f'Кривые безразличия: {key_x} и {key_y}', fontsize=16)
        ax.grid(True, alpha=0.2, zorder=0)
        
        handles, labels = ax.get_legend_handles_labels()
        by_label = dict(zip(labels, handles))
        ax.legend(by_label.values(), by_label.keys(), loc='best', fontsize=11, title="Уровень полезности")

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