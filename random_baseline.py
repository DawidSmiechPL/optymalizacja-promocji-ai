"""Losowy punkt odniesienia z identycznymi ograniczeniami."""
import random
import time
from decimal import Decimal
from fitness import DEFAULT_BUDGET, DEFAULT_MAX_PRODUCTS, budget_amount, evaluate, repair, solution_summary


def run_random(products, evaluations: int = 100 * 100, seed: int | None = 42, *,
               budget: float | Decimal = DEFAULT_BUDGET, max_products: int = DEFAULT_MAX_PRODUCTS) -> dict:
    if type(evaluations) is not int or evaluations < 1:
        raise ValueError("evaluations musi być dodatnią liczbą całkowitą")
    budget = budget_amount(budget, max_products)
    start = time.perf_counter()
    rng = random.Random(seed)
    best, best_fitness = [0] * len(products), 0.0
    for _ in range(evaluations):
        individual = [rng.randint(0, 1) for _ in products]
        repair(individual, products, budget, max_products)
        value = evaluate(individual, products, budget, max_products)[0]
        if value > best_fitness:
            best, best_fitness = individual, value
    return {"best_individual": best, "best_fitness": best_fitness,
            "summary": solution_summary(best, products), "evaluations": evaluations,
            "elapsed": time.perf_counter() - start}
