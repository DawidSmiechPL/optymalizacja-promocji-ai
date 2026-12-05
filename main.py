"""Pojedyncze uruchomienie programu."""
from pathlib import Path
from genetic_algorithm import load_products, run_genetic
from random_baseline import run_random
from visualization import plot_history, plot_comparison

ROOT = Path(__file__).parent


def print_result(title, result):
    print(f"\n{title}: fitness={result['best_fitness']:.2f}")
    print(f"Koszt promocji: {result['summary']['cost']:.2f} PLN; "
          f"liczba produktów: {result['summary']['count']}; "
          f"wynik finansowy: {result['summary']['financial_result']:.2f} PLN")
    for product in result["summary"]["products"]:
        print(f"- {product.id}: {product.name}")


if __name__ == "__main__":
    products = load_products(ROOT / "data" / "products.csv")
    genetic = run_genetic(products)
    baseline = run_random(products, evaluations=genetic["evaluations"])
    print(f"Liczba ocen każdej metody: {genetic['evaluations']}")
    (ROOT / "results").mkdir(exist_ok=True)
    print_result("Algorytm genetyczny", genetic)
    print_result("Losowanie z naprawą", baseline)
    plot_history(genetic["logbook"], ROOT / "results" / "fitness_generations.png")
    plot_comparison(genetic, baseline, ROOT / "results" / "comparison.png")
    print("\nWykresy zapisano w katalogu results/.")
