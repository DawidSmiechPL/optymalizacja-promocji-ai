"""Algorytm genetyczny DEAP dla doboru produktów promowanych."""
import csv
import random
import time
import math
from decimal import Decimal
from pathlib import Path
from threading import Lock
from deap import base, creator, tools
from fitness import (
    DEFAULT_BUDGET, DEFAULT_MAX_PRODUCTS, Product, budget_amount, evaluate, repair, solution_summary,
)


if not hasattr(creator, "FitnessMaxPromotion"):
    creator.create("FitnessMaxPromotion", base.Fitness, weights=(1.0,))
if not hasattr(creator, "PromotionIndividual"):
    creator.create("PromotionIndividual", list, fitness=creator.FitnessMaxPromotion)

_random_lock = Lock()


def load_products(path: str | Path) -> list[Product]:
    required = {"id", "name", "unit_margin", "forecast_sales", "promotion_cost", "stock"}
    products = []
    seen_ids = set()
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        header = reader.fieldnames or []
        missing = required.difference(header)
        if missing:
            raise ValueError(f"{path}: brak kolumn CSV: {', '.join(sorted(missing))}")
        if len(set(header)) != len(header):
            raise ValueError(f"{path}: powtórzone nazwy kolumn CSV")
        for row in reader:
            try:
                product_id = (row["id"] or "").strip()
                name = (row["name"] or "").strip()
                if not product_id or not name:
                    raise ValueError("id i name muszą być uzupełnione")
                if product_id in seen_ids:
                    raise ValueError(f"powtórzone ID produktu: {product_id}")
                product = Product(product_id, name, float(row["unit_margin"]),
                                  int(row["forecast_sales"]), float(row["promotion_cost"]),
                                  int(row["stock"]))
            except (TypeError, ValueError) as error:
                raise ValueError(f"{path}, wiersz {reader.line_num}: {error}") from error
            seen_ids.add(product_id)
            products.append(product)
    return products


def run_genetic(products: list[Product], population_size: int = 100,
                generations: int = 100, cx_prob: float = 0.8,
                mutation_prob: float = 0.2, bit_mutation_prob: float = 0.05,
                tournament_size: int = 3, seed: int | None = 42, *,
                budget: float | Decimal = DEFAULT_BUDGET, max_products: int = DEFAULT_MAX_PRODUCTS) -> dict:
    budget = budget_amount(budget, max_products)
    for name, value, minimum in (("population_size", population_size, 1),
                                  ("generations", generations, 0),
                                  ("tournament_size", tournament_size, 1)):
        if type(value) is not int or value < minimum:
            raise ValueError(f"{name} musi być liczbą całkowitą >= {minimum}")
    for value in (cx_prob, mutation_prob, bit_mutation_prob):
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("Prawdopodobieństwa muszą należeć do [0, 1]")
    start = time.perf_counter()
    toolbox = base.Toolbox()
    toolbox.register("bit", random.randint, 0, 1)
    toolbox.register("individual", tools.initRepeat, creator.PromotionIndividual,
                     toolbox.bit, n=len(products))
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)
    toolbox.register("evaluate", evaluate, products=products, budget=budget, max_products=max_products)
    toolbox.register("repair", repair, products=products, budget=budget, max_products=max_products)
    toolbox.register("select", tools.selTournament, tournsize=tournament_size)
    toolbox.register("mate", tools.cxTwoPoint)
    toolbox.register("mutate", tools.mutFlipBit, indpb=bit_mutation_prob)

    # Operatory DEAP korzystają z modułu random. Po przebiegu przywracamy stan wywołującego.
    with _random_lock:
        state = random.getstate()
        try:
            random.seed(seed)
            best, logbook, evaluations = _evolve(toolbox, population_size, generations, cx_prob, mutation_prob)
        finally:
            random.setstate(state)

    return {"best_individual": list(best), "best_fitness": best.fitness.values[0],
            "evaluations": evaluations,
            "summary": solution_summary(best, products), "logbook": logbook,
            "elapsed": time.perf_counter() - start, "parameters": {
                "population_size": population_size, "generations": generations,
                "cx_prob": cx_prob, "mutation_prob": mutation_prob,
                "bit_mutation_prob": bit_mutation_prob,
                "tournament_size": tournament_size}}


def _evolve(toolbox, population_size, generations, cx_prob, mutation_prob):
    population = toolbox.population(n=population_size)
    for ind in population:
        toolbox.repair(ind)
        ind.fitness.values = toolbox.evaluate(ind)
    evaluations = population_size
    hof = tools.HallOfFame(1)
    empty = creator.PromotionIndividual([0] * len(population[0]))
    empty.fitness.values = (0.0,)
    hof.update([empty])
    stats = tools.Statistics(lambda ind: ind.fitness.values[0])
    stats.register("avg", lambda values: sum(values) / len(values))
    stats.register("min", min)
    stats.register("max", max)
    logbook = tools.Logbook()
    generation_evaluations = population_size
    for generation in range(generations + 1):
        record = stats.compile(population)
        record["generation"] = generation
        record["evaluations"] = generation_evaluations
        logbook.record(**record)
        hof.update(population)
        if generation == generations:
            break
        offspring = list(map(toolbox.clone, toolbox.select(population, population_size)))
        for first, second in zip(offspring[::2], offspring[1::2]):
            if random.random() < cx_prob and len(first) >= 2:
                toolbox.mate(first, second)
                del first.fitness.values, second.fitness.values
        for ind in offspring:
            if random.random() < mutation_prob:
                toolbox.mutate(ind)
                del ind.fitness.values
            toolbox.repair(ind)
        invalid = [ind for ind in offspring if not ind.fitness.valid]
        for ind in invalid:
            ind.fitness.values = toolbox.evaluate(ind)
        generation_evaluations = len(invalid)
        evaluations += generation_evaluations
        population[:] = offspring
    return hof[0], logbook, evaluations
