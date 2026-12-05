"""Dokładne rozwiązanie dla ograniczonego budżetu i liczby produktów."""
from decimal import Decimal
from fitness import DEFAULT_BUDGET, DEFAULT_MAX_PRODUCTS, budget_amount, solution_summary


def solve_exact(products, *, budget=DEFAULT_BUDGET, max_products=DEFAULT_MAX_PRODUCTS):
    budget = budget_amount(budget, max_products)
    limit = min(max_products, len(products))
    # Dla każdej liczby produktów zapamiętujemy najlepszy zestaw przy danym koszcie.
    states = [{Decimal(0): (Decimal(0), ())}] + [{} for _ in range(limit)]
    for index, product in enumerate(products):
        if product.cost_amount > budget or product.benefit_amount <= 0:
            continue
        for count in range(min(limit, index + 1), 0, -1):
            for cost, (benefit, indices) in states[count - 1].items():
                new_cost = cost + product.cost_amount
                if new_cost > budget:
                    continue
                new_benefit = benefit + product.benefit_amount
                previous = states[count].get(new_cost)
                if previous is None or new_benefit > previous[0]:
                    states[count][new_cost] = (new_benefit, indices + (index,))

    candidates = ((benefit, cost, indices) for group in states for cost, (benefit, indices) in group.items())
    best, _, chosen = max(candidates, key=lambda item: (item[0], -item[1], -len(item[2])))
    individual = [0] * len(products)
    for index in chosen:
        individual[index] = 1
    return {"best_individual": individual, "best_fitness": float(best),
            "summary": solution_summary(individual, products)}
