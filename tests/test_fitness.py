import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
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
