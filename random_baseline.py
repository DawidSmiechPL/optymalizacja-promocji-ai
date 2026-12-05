"""Losowy punkt odniesienia z identycznymi ograniczeniami."""
import random
import time
from fitness import evaluate, repair, solution_summary


def run_random(products, evaluations: int = 100 * 100, seed: int | None = 42) -> dict:
    if not isinstance(evaluations, int) or evaluations < 1:
        raise ValueError("evaluations musi być dodatnią liczbą całkowitą")
    start = time.perf_counter()
    if seed is not None:
        random.seed(seed)
    best, best_fitness = None, float("-inf")
    for _ in range(evaluations):
        individual = [random.randint(0, 1) for _ in products]
        repair(individual, products)
        value = evaluate(individual, products)[0]
        if value > best_fitness:
            best, best_fitness = individual, value
    return {"best_individual": best, "best_fitness": best_fitness,
            "summary": solution_summary(best, products), "evaluations": evaluations,
            "elapsed": time.perf_counter() - start}
