"""Niezależna kontrola zapisanych wyników pełnej serii eksperymentów."""
import csv
import statistics
from pathlib import Path
from PIL import Image


def main():
    results = Path(__file__).resolve().parents[1] / "results"
    with (results / "experiments.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    with (results / "experiments_summary.csv").open(encoding="utf-8", newline="") as file:
        summaries = list(csv.DictReader(file))
    assert len(rows) == 90 and len(summaries) == 9
    keys = [(row["parameter"], row["value"]) for row in summaries]
    assert len(set(keys)) == 9
    for summary, (parameter, value) in zip(summaries, keys):
        group = [row for row in rows if row["parameter"] == parameter and row["value"] == value]
        assert len(group) == int(summary["runs"]) == 10
        assert {int(row["seed"]) for row in group} == set(range(1000, 1010))
        for key in ("best_fitness", "random_best_fitness", "time_seconds", "random_time_seconds",
                    "evaluations", "population_mean_fitness", "population_worst_fitness"):
            values = [float(row[key]) for row in group]
            assert abs(statistics.mean(values) - float(summary[key + "_mean"])) < 1e-9
            assert abs(statistics.stdev(values) - float(summary[key + "_std"])) < 1e-9
    for row in rows:
        assert int(row["evaluations"]) == int(row["random_evaluations"]) > 0
        assert 0 <= float(row["cost"]) <= 3000 and 0 <= int(row["count"]) <= 8
        assert 0 <= float(row["random_cost"]) <= 3000 and 0 <= int(row["random_count"]) <= 8
    for name in ("fitness_generations", "comparison", "generations", "population_size", "mutation_prob"):
        with Image.open(results / f"{name}.png") as image:
            assert image.format == "PNG"
            image.verify()
    print("OK: 90 par przebiegów, 9 ustawień, statystyki, ograniczenia, budżety ocen i 5 wykresów PNG.")


if __name__ == "__main__":
    main()
