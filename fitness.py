"""Model danych i funkcja celu dla problemu promocji produktów."""
from dataclasses import dataclass
from typing import Sequence
import math


@dataclass(frozen=True)
class Product:
    id: str
    name: str
    unit_margin: float
    forecast_sales: int
    promotion_cost: float
    stock: int

    def __post_init__(self):
        if not math.isfinite(self.unit_margin):
            raise ValueError("Marża musi być skończona")
        if not math.isfinite(self.promotion_cost) or self.promotion_cost < 0:
            raise ValueError("Koszt promocji musi być skończony i nieujemny")
        for value in (self.forecast_sales, self.stock):
            if not isinstance(value, int) or value < 0:
                raise ValueError("Sprzedaż i stan muszą być nieujemnymi liczbami całkowitymi")

    @property
    def effective_sales(self) -> int:
        return min(self.forecast_sales, self.stock)

    @property
    def benefit(self) -> float:
        return self.unit_margin * self.effective_sales - self.promotion_cost


def validate(individual, products, budget=3000.0, max_products=8):
    if len(individual) != len(products) or any(bit not in (0, 1) for bit in individual):
        raise ValueError("Chromosom musi zawierać dokładnie jeden bit na produkt")
    if not math.isfinite(budget) or budget < 0:
        raise ValueError("Budżet musi być skończony i nieujemny")
    if not isinstance(max_products, int) or max_products < 0:
        raise ValueError("Limit produktów musi być nieujemną liczbą całkowitą")


def evaluate(individual: Sequence[int], products: Sequence[Product],
             budget: float = 3000.0, max_products: int = 8,
             budget_penalty: float = 1000.0,
             count_penalty: float = 1000.0) -> tuple[float]:
    """Zwraca fitness z karą; GA ocenia osobniki po naprawie ograniczeń."""
    validate(individual, products, budget, max_products)
    if any(not math.isfinite(p) or p < 0 for p in (budget_penalty, count_penalty)):
        raise ValueError("Kary muszą być skończone i nieujemne")
    selected = [p for bit, p in zip(individual, products) if bit]
    cost = sum(p.promotion_cost for p in selected)
    count = len(selected)
    value = sum(p.benefit for p in selected)
    penalty = max(0.0, cost - budget) * budget_penalty
    penalty += max(0, count - max_products) * count_penalty
    return (value - penalty,)


def repair(individual: list[int], products: Sequence[Product],
           budget: float = 3000.0, max_products: int = 8) -> list[int]:
    """Naprawia osobnika, usuwając najmniej opłacalne wybrane produkty."""
    validate(individual, products, budget, max_products)
    while True:
        selected = [i for i, bit in enumerate(individual) if bit]
        cost = sum(products[i].promotion_cost for i in selected)
        if len(selected) <= max_products and cost <= budget:
            return individual
        remove = min(selected, key=lambda i: products[i].benefit)
        individual[remove] = 0


def solution_summary(individual: Sequence[int], products: Sequence[Product]) -> dict:
    validate(individual, products)
    selected = [p for bit, p in zip(individual, products) if bit]
    return {
        "products": selected,
        "count": len(selected),
        "cost": sum(p.promotion_cost for p in selected),
        "financial_result": sum(p.benefit for p in selected),
    }
