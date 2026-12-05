from TrueSolutionVer3 import AdditiveUSolver
import numpy as np

criteria_data = {
    'k1': {
        'name': 'Зарплата',
        'k_vals': np.array([50, 75, 100, 125, 150, 175, 200]),
        'is_maximized': True
    },
    'k2': {
        'name': 'Творчество',
        'k_vals': np.array([20, 30, 40, 50, 60]),
        'is_maximized': True
    },
    'k3': {
        'name': 'Время в пути',
        'k_vals': np.array([20, 30, 40, 50, 60, 70]),
        'is_maximized': False
    }
}

table = {
    'x1': {'k1': 100, 'k2': 50, 'k3': 30},
    'x2': {'k1': 140, 'k2': 30, 'k3': 50},
    'x3': {'k1': 170, 'k2': 25, 'k3': 45},
    'x4': {'k1': 130, 'k2': 15, 'k3': 10},
    'x5': {'k1': 140, 'k2': 40, 'k3': 40}
}

# ВАЖНО: явно задаём пару эквивалентных решений для вычисления j
# Согласно п.4 методички ЛПР указывает два эквивалентных решения.
# Для 3 критериев j вычисляется для пары критериев (k1, k2), а k3
# агрегируется с равным весом (или по аналогии — см. ниже).
# Здесь выбираем пару, лежащую примерно на одной кривой безразличия.
equivalent_pair = ('x1', 'x5')   # x1 и x5 близки по полезности — замените на реальные данные ЛПР

solver = AdditiveUSolver(
    criteria_data=criteria_data,
    table=table,
    equivalent_pair=equivalent_pair
)

solver.solve()

solver.plot_utility_curves()
solver.plot_indifference_curves('k1', 'k2')
solver.plot_indifference_curves('k1', 'k3')
solver.plot_indifference_curves('k2', 'k3')