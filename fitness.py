"""Model danych i funkcja celu dla problemu promocji produktów."""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Sequence
import math


DEFAULT_BUDGET = 3000.0
DEFAULT_MAX_PRODUCTS = 8


def budget_amount(budget, max_products):
    if isinstance(budget, bool) or not isinstance(budget, (int, float, Decimal)):
        raise ValueError("Budżet musi być skończony i nieujemny")
    amount = budget if isinstance(budget, Decimal) else Decimal(str(budget))
    if not amount.is_finite() or amount < 0:
        raise ValueError("Budżet musi być skończony i nieujemny")
    if type(max_products) is not int or max_products < 0:
        raise ValueError("Limit produktów musi być nieujemną liczbą całkowitą")
    return amount


@dataclass(frozen=True)
class Product:
    id: str
    name: str
    unit_margin: float
    forecast_sales: int
    promotion_cost: float
    stock: int
    cost_amount: Decimal = field(init=False, repr=False, compare=False)
    benefit_amount: Decimal = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        if isinstance(self.unit_margin, bool) or not math.isfinite(self.unit_margin):
            raise ValueError("Marża musi być skończona")
        if (isinstance(self.promotion_cost, bool) or not math.isfinite(self.promotion_cost)
                or self.promotion_cost < 0):
            raise ValueError("Koszt promocji musi być skończony i nieujemny")
        for value in (self.forecast_sales, self.stock):
            if type(value) is not int or value < 0:
                raise ValueError("Sprzedaż i stan muszą być nieujemnymi liczbami całkowitymi")
        cost = Decimal(str(self.promotion_cost))
        benefit = Decimal(str(self.unit_margin)) * self.effective_sales - cost
        object.__setattr__(self, "cost_amount", cost)
        object.__setattr__(self, "benefit_amount", benefit)

    @property
    def effective_sales(self) -> int:
        return min(self.forecast_sales, self.stock)

    @property
    def benefit(self) -> float:
        return float(self.benefit_amount)


def validate(individual, products, budget=DEFAULT_BUDGET, max_products=DEFAULT_MAX_PRODUCTS):
    if len(individual) != len(products) or any(type(bit) is not int or bit not in (0, 1) for bit in individual):
        raise ValueError("Chromosom musi zawierać dokładnie jeden bit na produkt")
    return budget_amount(budget, max_products)


def evaluate(individual: Sequence[int], products: Sequence[Product],
             budget: float | Decimal = DEFAULT_BUDGET, max_products: int = DEFAULT_MAX_PRODUCTS,
             budget_penalty: float = 1000.0,
             count_penalty: float = 1000.0) -> tuple[float]:
    """Zwraca ocenę zestawu. Kary dotyczą wejścia przekraczającego limity."""
    budget = validate(individual, products, budget, max_products)
    if any(not math.isfinite(p) or p < 0 for p in (budget_penalty, count_penalty)):
        raise ValueError("Kary muszą być skończone i nieujemne")
    selected = [p for bit, p in zip(individual, products) if bit]
    cost = sum(p.cost_amount for p in selected)
    count = len(selected)
    value = sum(p.benefit_amount for p in selected)
    penalty = float(max(0, cost - budget)) * budget_penalty
    penalty += max(0, count - max_products) * count_penalty
    return (float(value) - penalty,)


def repair(individual: list[int], products: Sequence[Product],
           budget: float | Decimal = DEFAULT_BUDGET, max_products: int = DEFAULT_MAX_PRODUCTS) -> list[int]:
    """Redukuje liczbę pozycji według korzyści, a potem koszt według korzyści na złoty."""
    budget = validate(individual, products, budget, max_products)
    selected = [i for i, bit in enumerate(individual) if bit]
    excess = len(selected) - max_products
    if excess > 0:
        selected.sort(key=lambda i: products[i].benefit_amount)
        for i in selected[:excess]:
            individual[i] = 0
        selected = selected[excess:]

    cost = sum(products[i].cost_amount for i in selected)
    if cost > budget:
        paid = [i for i in selected if products[i].cost_amount > 0]
        paid.sort(key=lambda i: (products[i].benefit_amount / products[i].cost_amount, i))
        for i in paid:
            individual[i] = 0
            cost -= products[i].cost_amount
            if cost <= budget:
                break
    return individual


def solution_summary(individual: Sequence[int], products: Sequence[Product]) -> dict:
    validate(individual, products)
    selected = [p for bit, p in zip(individual, products) if bit]
    return {
        "products": selected,
        "count": len(selected),
        "cost": float(sum(p.cost_amount for p in selected)),
        "financial_result": float(sum(p.benefit_amount for p in selected)),
    }
