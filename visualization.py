"""Wykresy wyników zapisujące się bez użycia interfejsu graficznego."""
import statistics

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


GENETIC_COLOR = "#1c5d86"
RANDOM_COLOR = "#a84e24"


def plot_history(logbook, path):
    generations = logbook.select("generation")
    plt.figure(figsize=(7.6, 3.8))
    plt.plot(generations, logbook.select("max"), color=GENETIC_COLOR, label="Najlepszy w populacji")
    plt.plot(generations, logbook.select("avg"), color=RANDOM_COLOR, label="Średni w populacji")
    plt.plot(generations, logbook.select("min"), color="#727981", label="Najgorszy w populacji")
    plt.xlabel("Generacja")
    plt.ylabel("Fitness [zł]")
    plt.title("Fitness w kolejnych generacjach")
    plt.legend(loc="lower right")
    plt.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def plot_comparison(genetic, random_result, path):
    plt.figure(figsize=(6.4, 3.8))
    bars = plt.bar(["Algorytm genetyczny", "Losowanie z naprawą"],
                   [genetic["best_fitness"], random_result["best_fitness"]],
                   color=[GENETIC_COLOR, RANDOM_COLOR], width=0.55)
    plt.bar_label(bars, padding=4, fmt=lambda value: f"{value:,.2f}".replace(",", " ").replace(".", ","))
    plt.ylabel("Najlepszy fitness [zł]")
    plt.title("Porównanie metod przy równym budżecie ocen")
    plt.margins(y=0.15)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def plot_experiment(rows, value_key, parameter, path):
    values = sorted(set(row[value_key] for row in rows))
    plt.figure(figsize=(6.4, 3.8))
    for key, label, style, color in (
        ("best_fitness", "Algorytm genetyczny", "o-", GENETIC_COLOR),
        ("random_best_fitness", "Losowanie z naprawą", "x--", RANDOM_COLOR),
    ):
        groups = [[row[key] for row in rows if row[value_key] == value] for value in values]
        means = [statistics.mean(group) for group in groups]
        deviations = [statistics.stdev(group) if len(group) > 1 else 0 for group in groups]
        plt.errorbar(values, means, yerr=deviations, fmt=style, color=color,
                     capsize=4, markersize=7, markerfacecolor="none", label=label)
    labels = {"generations": "Liczba generacji", "population_size": "Wielkość populacji",
              "mutation_prob": "Prawdopodobieństwo mutacji osobnika"}
    plt.xticks(values, [str(value).replace(".", ",") for value in values])
    plt.ticklabel_format(axis="y", style="plain", useOffset=False)
    plt.xlabel(labels[parameter])
    plt.ylabel("Średni najlepszy fitness ± SD [zł]")
    plt.legend()
    plt.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()


def plot_budget_gaps(summaries, path):
    evaluations = [row["evaluations_mean"] for row in summaries]
    plt.figure(figsize=(7, 4))
    for metric, label, color in (("genetic_gap", "Algorytm genetyczny", GENETIC_COLOR),
                                 ("random_gap", "Losowanie z naprawą", RANDOM_COLOR)):
        plt.errorbar(evaluations, [row[metric + "_mean"] for row in summaries],
                     yerr=[row[metric + "_std"] for row in summaries],
                     marker="o", capsize=4, label=label, color=color)
    plt.axhline(0, color="#727981", linestyle=":")
    plt.xticks(evaluations, [str(round(value)) for value in evaluations])
    plt.xlabel("Średnia liczba ocen na metodę")
    plt.ylabel("Luka do optimum [zł]")
    plt.legend()
    plt.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(path, dpi=160)
    plt.close()
