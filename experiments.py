"""Powtarzalne eksperymenty z równym budżetem ocen obu metod."""
import argparse
import csv
import statistics
from pathlib import Path
from exact_solution import solve_exact
from fitness import DEFAULT_BUDGET, DEFAULT_MAX_PRODUCTS, budget_amount
from genetic_algorithm import load_products, run_genetic
from random_baseline import run_random
from visualization import plot_budget_gaps, plot_experiment

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
BASE = {"population_size": 100, "generations": 100, "mutation_prob": 0.2}
METRICS = ("best_fitness", "random_best_fitness", "time_seconds", "random_time_seconds",
           "evaluations", "population_mean_fitness", "population_worst_fitness")


def compare_methods(products, seed, *, budget=DEFAULT_BUDGET, max_products=DEFAULT_MAX_PRODUCTS, **params):
    result = run_genetic(products, seed=seed, budget=budget, max_products=max_products, **params)
    baseline = run_random(products, evaluations=result["evaluations"], seed=seed,
                          budget=budget, max_products=max_products)
    return {"best_fitness": result["best_fitness"],
            "population_mean_fitness": result["logbook"][-1]["avg"],
            "population_worst_fitness": result["logbook"][-1]["min"],
            "evaluations": result["evaluations"],
            "random_evaluations": baseline["evaluations"],
            "random_best_fitness": baseline["best_fitness"],
            "cost": result["summary"]["cost"], "count": result["summary"]["count"],
            "random_cost": baseline["summary"]["cost"], "random_count": baseline["summary"]["count"],
            "time_seconds": result["elapsed"], "random_time_seconds": baseline["elapsed"]}


def summarize(group, label, metrics=METRICS):
    summary = {**label, "runs": len(group)}
    for key in metrics:
        scores = [row[key] for row in group]
        summary[key + "_mean"] = statistics.mean(scores)
        summary[key + "_std"] = statistics.stdev(scores)
    return summary


def write_results(directory, rows, summaries):
    directory.mkdir(parents=True, exist_ok=True)
    for name, records in (("experiments.csv", rows), ("experiments_summary.csv", summaries)):
        with (directory / name).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)


def read_catalog(runs):
    if type(runs) is not int or runs < 10:
        raise ValueError("Eksperyment wymaga co najmniej 10 uruchomień")
    return load_products(ROOT / "data" / "products.csv")


def run_experiments(runs: int = 10, *, output_dir: Path = RESULTS):
    products = read_catalog(runs)
    rows, summaries = [], []
    for parameter, values in {"generations": [50, 100, 200],
                              "population_size": [50, 100, 200],
                              "mutation_prob": [0.05, 0.1, 0.2]}.items():
        for value in values:
            group = []
            for run in range(runs):
                params = dict(BASE)
                params[parameter] = value
                seed = 1000 + run
                group.append({"parameter": parameter, "value": value,
                              "run": run + 1, "seed": seed, **params,
                              **compare_methods(products, seed, **params)})
            rows.extend(group)
            summaries.append(summarize(group, {"parameter": parameter, "value": value}))
    write_results(output_dir, rows, summaries)
    for parameter in ("generations", "population_size", "mutation_prob"):
        plot_experiment([r for r in rows if r["parameter"] == parameter],
                        "value", parameter, output_dir / f"{parameter}.png")
    return rows


def run_budget_experiments(budget=1200, max_products=DEFAULT_MAX_PRODUCTS, runs: int = 10,
                           *, output_dir: Path = RESULTS / "limited_budget"):
    budget = budget_amount(budget, max_products)
    products = read_catalog(runs)
    exact = solve_exact(products, budget=budget, max_products=max_products)
    optimum = exact["best_fitness"]
    rows, summaries = [], []
    for generations in (2, 7, 20):
        params = {**BASE, "population_size": 25, "generations": generations}
        label = {"parameter": "generations", "value": generations, "budget": budget,
                 "max_products": max_products, "exact_fitness": optimum,
                 "exact_cost": exact["summary"]["cost"], "exact_count": exact["summary"]["count"]}
        group = []
        for run in range(runs):
            seed = 1000 + run
            measured = compare_methods(products, seed, budget=budget, max_products=max_products, **params)
            group.append({**label, "run": run + 1, "seed": seed, **params, **measured,
                          "genetic_gap": optimum - measured["best_fitness"],
                          "random_gap": optimum - measured["random_best_fitness"]})
        rows.extend(group)
        summaries.append(summarize(group, label, (*METRICS, "genetic_gap", "random_gap")))
    write_results(output_dir, rows, summaries)
    plot_budget_gaps(summaries, output_dir / "optimality_gap.png")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=float, help="Budżet w złotych w dodatkowym eksperymencie")
    parser.add_argument("--max-products", type=int, help="Limit produktów w dodatkowym eksperymencie")
    parser.add_argument("--output-dir", type=Path, help="Katalog zapisu CSV i wykresów")
    args = parser.parse_args()
    if args.budget is None and args.max_products is None:
        output = args.output_dir or RESULTS
        run_experiments(output_dir=output)
    else:
        budget = args.budget if args.budget is not None else DEFAULT_BUDGET
        max_products = args.max_products if args.max_products is not None else DEFAULT_MAX_PRODUCTS
        output = args.output_dir or RESULTS / "limited_budget"
        try:
            run_budget_experiments(budget, max_products, output_dir=output)
        except ValueError as error:
            parser.error(str(error))
    print(f"Wyniki zapisano w {output}")


if __name__ == "__main__":
    main()
