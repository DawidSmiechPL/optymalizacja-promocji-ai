"""Powtarzalne eksperymenty z równym budżetem ocen obu metod."""
import csv
import statistics
from pathlib import Path
from genetic_algorithm import load_products, run_genetic
from random_baseline import run_random
from visualization import plot_experiment

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
BASE = {"population_size": 100, "generations": 100, "mutation_prob": 0.2}


def run_experiments(runs: int = 10):
    if not isinstance(runs, int) or runs < 10:
        raise ValueError("Eksperyment wymaga co najmniej 10 uruchomień")
    products = load_products(ROOT / "data" / "products.csv")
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
                result = run_genetic(products, seed=seed, **params)
                baseline = run_random(products, evaluations=result["evaluations"], seed=seed)
                group.append({"parameter": parameter, "value": value,
                              "run": run + 1, "seed": seed, **params,
                              "best_fitness": result["best_fitness"],
                              "population_mean_fitness": result["logbook"][-1]["avg"],
                              "population_worst_fitness": result["logbook"][-1]["min"],
                              "evaluations": result["evaluations"],
                              "random_evaluations": baseline["evaluations"],
                              "random_best_fitness": baseline["best_fitness"],
                              "cost": result["summary"]["cost"],
                              "count": result["summary"]["count"],
                              "random_cost": baseline["summary"]["cost"],
                              "random_count": baseline["summary"]["count"],
                              "time_seconds": result["elapsed"],
                              "random_time_seconds": baseline["elapsed"]})
            rows.extend(group)
            summary = {"parameter": parameter, "value": value, "runs": runs}
            for key in ("best_fitness", "random_best_fitness", "time_seconds", "random_time_seconds",
                        "evaluations", "population_mean_fitness", "population_worst_fitness"):
                scores = [row[key] for row in group]
                summary[key + "_mean"] = statistics.mean(scores)
                summary[key + "_std"] = statistics.stdev(scores)
            summaries.append(summary)
    RESULTS.mkdir(exist_ok=True)
    for name, records in (("experiments.csv", rows), ("experiments_summary.csv", summaries)):
        with open(RESULTS / name, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    for parameter in ("generations", "population_size", "mutation_prob"):
        plot_experiment([r for r in rows if r["parameter"] == parameter],
                        "value", parameter, RESULTS / f"{parameter}.png")
    return rows


if __name__ == "__main__":
    run_experiments()
    print("Eksperymenty zakończone. Wyniki CSV i wykresy zapisano w katalogu results/.")
