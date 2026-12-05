from decimal import Decimal
from itertools import product
from exact_solution import solve_exact
from fitness import Product, evaluate, repair, solution_summary


def products():
    return [Product("A", "A", 10, 100, 50, 4), Product("B", "B", 20, 2, 30, 10),
            Product("C", "C", 5, 10, 40, 10)]


def test_fitness_uses_stock_limit():
    assert evaluate([1, 0, 0], products())[0] == -10


def test_budget_repair():
    ps = products(); individual = [1, 1, 1]
    repair(individual, ps, budget=60)
    assert solution_summary(individual, ps)["cost"] <= 60


def test_product_count_repair():
    ps = products(); individual = [1, 1, 1]
    repair(individual, ps, budget=1000, max_products=2)
    assert sum(individual) <= 2


def test_final_solution_is_valid():
    ps = products(); individual = repair([1, 1, 1], ps, budget=60, max_products=2)
    summary = solution_summary(individual, ps)
    assert summary["cost"] <= 60 and summary["count"] <= 2


def test_costs_exactly_at_budget():
    costs = (16.21, 529.57, 192.75, 2177.78, 83.69)
    catalog = [Product(str(i), "Produkt", 10_000, 1, cost, 1) for i, cost in enumerate(costs)]
    selected = [1] * len(catalog)
    assert repair(selected, catalog) == [1, 1, 1, 1, 1]
    assert evaluate(selected, catalog) == (47_000.0,)
    assert solution_summary(selected, catalog)["cost"] == 3000.0


def test_repair_uses_benefit_per_cost_and_keeps_free_selection():
    catalog = [Product("A", "A", 17, 1, 8, 1), Product("B", "B", 10, 1, 3, 1),
               Product("C", "C", 10, 1, 3, 1), Product("D", "D", 1, 1, 0, 1)]
    assert repair([1, 1, 1, 1], catalog, budget=6, max_products=4) == [0, 1, 1, 1]


def test_exact_solution_matches_enumeration():
    catalog = products() + [Product("D", "D", 1, 1, 0.1, 1), Product("E", "E", 1, 1, 0, 1)]
    for budget in (Decimal("0"), Decimal("0.10"), Decimal("60"), Decimal("70.10")):
        for limit in (0, 1, 3, len(catalog)):
            feasible = [bits for bits in product((0, 1), repeat=len(catalog))
                        if sum(bits) <= limit and sum(
                            Decimal(str(p.promotion_cost)) for bit, p in zip(bits, catalog) if bit) <= budget]
            expected = max(evaluate(bits, catalog, budget=budget, max_products=limit)[0] for bits in feasible)
            out = solve_exact(catalog, budget=budget, max_products=limit)
            assert out["best_individual"] in [list(bits) for bits in feasible]
            assert out["best_fitness"] == expected
