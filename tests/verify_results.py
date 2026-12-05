"""Kontrola zapisanych eksperymentów i odtwarzanie wyników z kodu."""
import argparse
import csv
import math
import statistics
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE_GROUPS = {("generations", n) for n in ("50", "100", "200")} | {
    ("population_size", n) for n in ("50", "100", "200")
} | {("mutation_prob", p) for p in ("0.05", "0.1", "0.2")}
BUDGET_GROUPS = {("generations", n) for n in ("2", "7", "20")}
METRICS = ("best_fitness", "random_best_fitness", "time_seconds", "random_time_seconds",
           "evaluations", "population_mean_fitness", "population_worst_fitness")
TIMES = {"time_seconds", "random_time_seconds"}
FILES = ("experiments.csv", "experiments_summary.csv")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def verify_csv(directory, expected_groups, budget, limit, metrics=METRICS):
    rows, summaries = [read_csv(directory / name) for name in FILES]
    keys = [(row["parameter"], row["value"]) for row in summaries]
    require(set(keys) == expected_groups and len(keys) == len(expected_groups), f"Błędne grupy w {directory}")
    require(len(rows) == 10 * len(keys), f"Błędna liczba prób w {directory}")
    for summary, key in zip(summaries, keys):
        group = [row for row in rows if (row["parameter"], row["value"]) == key]
        require(len(group) == int(summary["runs"]) == 10, f"Błędna liczba prób w grupie {key}")
        require({int(row["seed"]) for row in group} == set(range(1000, 1010)), f"Błędne ziarna w grupie {key}")
        for metric in metrics:
            values = [float(row[metric]) for row in group]
            for statistic, expected in (("mean", statistics.mean(values)), ("std", statistics.stdev(values))):
                reported = float(summary[f"{metric}_{statistic}"])
                require(math.isclose(expected, reported, rel_tol=0, abs_tol=1e-9),
                        f"Błędne {statistic} dla {metric} w grupie {key}")
    for row in rows:
        require(int(row["evaluations"]) == int(row["random_evaluations"]) > 0, "Nierówna liczba ocen")
        for prefix in ("", "random_"):
            require(0 <= float(row[prefix + "cost"]) <= budget, "Przekroczony koszt")
            require(0 <= int(row[prefix + "count"]) <= limit, "Przekroczony limit produktów")
        if "exact_fitness" in row:
            require(float(row["budget"]) == budget and int(row["max_products"]) == limit,
                    "Zapisane limity różnią się od konfiguracji scenariusza")
            require(0 <= float(row["exact_cost"]) <= budget and 0 <= int(row["exact_count"]) <= limit,
                    "Rozwiązanie dokładne narusza ograniczenia")
            optimum = float(row["exact_fitness"])
            for gap, metric in (("genetic_gap", "best_fitness"), ("random_gap", "random_best_fitness")):
                distance = optimum - float(row[metric])
                require(distance >= 0 and math.isclose(float(row[gap]), distance), "Błędna luka do optimum")


def verify_png(path):
    with Image.open(path) as image:
        require(image.format == "PNG", f"Nieprawidłowy format pliku {path}")
        image.verify()


def replay(directory, arguments):
    with TemporaryDirectory() as output:
        subprocess.run([sys.executable, str(ROOT / "experiments.py"), *arguments, "--output-dir", output],
                       cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        variable_fields = TIMES | {f"{name}_{stat}" for name in TIMES for stat in ("mean", "std")}
        for name in FILES:
            stored = read_csv(directory / name)
            regenerated = read_csv(Path(output) / name)
            require(len(stored) == len(regenerated), f"Kod dał inną liczbę wierszy w {name}")
            for number, (a, b) in enumerate(zip(stored, regenerated), start=2):
                old = {key: value for key, value in a.items() if key not in variable_fields}
                new = {key: value for key, value in b.items() if key not in variable_fields}
                require(old == new, f"{directory.name}/{name}, wiersz {number} różni się od wyniku programu")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="Odtwórz także dłuższy eksperyment bazowy")
    args = parser.parse_args()
    results = ROOT / "results"
    limited = results / "limited_budget"
    verify_csv(results, BASE_GROUPS, 3000, 8)
    verify_csv(limited, BUDGET_GROUPS, 1200, 8, (*METRICS, "genetic_gap", "random_gap"))
    for name in ("fitness_generations", "comparison", "generations", "population_size", "mutation_prob"):
        verify_png(results / f"{name}.png")
    verify_png(limited / "optimality_gap.png")
    replay(limited, ["--budget", "1200", "--max-products", "8"])
    if args.replay:
        replay(results, [])
    print("OK. Zweryfikowano CSV i 6 wykresów oraz odtworzono wyniki "
          + ("obu eksperymentów." if args.replay else "wariantu z budżetem 1200 zł."))


if __name__ == "__main__":
    main()
