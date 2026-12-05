"""Testy doboru produktów, operatorów DEAP i odczytu danych."""
import random
from pathlib import Path
from unittest.mock import patch
import pytest
from deap import tools
import genetic_algorithm as ga
from exact_solution import solve_exact
from fitness import Product, evaluate, repair
from random_baseline import run_random
from visualization import plot_experiment
import visualization


def catalog():
    return ga.load_products(Path(__file__).parents[1] / "data/products.csv")


CSV_HEADER = "id,name,unit_margin,forecast_sales,promotion_cost,stock\n"


def test_load_products_with_bom(tmp_path):
    path = tmp_path / "products.csv"
    path.write_text(CSV_HEADER + " P01 , Żarówka ,10.5,4,12.25,3\n", encoding="utf-8-sig")
    assert ga.load_products(path) == [Product("P01", "Żarówka", 10.5, 4, 12.25, 3)]


@pytest.mark.parametrize("contents, message", [
    ("id,name\nP01,Produkt\n", "brak kolumn CSV"),
    ("id," + CSV_HEADER, "powtórzone nazwy kolumn CSV"),
    (CSV_HEADER + "P01,A,10,5,20,7\nP01,B,10,5,20,7\n", "wiersz 3: powtórzone ID produktu"),
    (CSV_HEADER + "P01,,10,5,20,7\n", "wiersz 2: id i name"),
    (CSV_HEADER + "P01,A,10,5,-20,7\n", "wiersz 2: Koszt promocji"),
])
def test_load_products_reports_invalid_csv(tmp_path, contents, message):
    path = tmp_path / "products.csv"
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        ga.load_products(path)


def test_empty_and_zero_stock():
    assert evaluate([], []) == (0,)
    p = Product("A", "A", 10, 100, 50, 0)
    assert evaluate([0], [p]) == (0,)
    assert evaluate([1], [p]) == (-50,)
    assert repair([1], [p], budget=0) == [0]


def test_penalties_and_boundary():
    ps = [Product(str(i), "A", 100, 10, 400, 10) for i in range(9)]
    assert evaluate([1]*9, ps) == (5400 - 600000 - 1000,)
    assert sum(repair([1]*9, ps)) == 7
    assert evaluate([1], [ps[0]], budget=400, max_products=1) == (600,)


@pytest.mark.parametrize("bits", [[1], [0]*29+[2], [0]*29+[True]])
def test_invalid_chromosome(bits):
    with pytest.raises(ValueError):
        evaluate(bits, catalog())


@pytest.mark.parametrize("kwargs", [{"promotion_cost": -1}, {"promotion_cost": float("nan")},
                                      {"stock": -1}, {"forecast_sales": 1.5},
                                      {"unit_margin": float("inf")}, {"unit_margin": True},
                                      {"promotion_cost": False}, {"stock": True}, {"forecast_sales": False}])
def test_invalid_product(kwargs):
    values = dict(id="A", name="A", unit_margin=1, forecast_sales=1, promotion_cost=1, stock=1)
    values.update(kwargs)
    with pytest.raises(ValueError):
        Product(**values)


@pytest.mark.parametrize("kwargs", [{"population_size": 0}, {"generations": -1},
                                      {"mutation_prob": 2}, {"cx_prob": float("nan")},
                                      {"tournament_size": 0}])
def test_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        ga.run_genetic(catalog(), **kwargs)


@pytest.mark.parametrize("size", [0, 1])
def test_short_catalog(size):
    result = ga.run_genetic(catalog()[:size], population_size=6, generations=3, cx_prob=1)
    assert len(result["best_individual"]) == size
    assert result["best_fitness"] == evaluate(result["best_individual"], catalog()[:size])[0]


def test_invalid_baseline_and_limits():
    with pytest.raises(ValueError):
        run_random(catalog(), evaluations=0)
    with pytest.raises(ValueError):
        repair([], [], budget=-1)
    with pytest.raises(ValueError):
        repair([], [], max_products=-1)


def test_operators_fitness_statistics_and_hof():
    ps = catalog()
    with patch.object(ga, "evaluate", wraps=evaluate) as evaluator, \
         patch.object(tools, "selTournament", wraps=tools.selTournament) as select, \
         patch.object(tools, "cxTwoPoint", wraps=tools.cxTwoPoint) as mate, \
         patch.object(tools, "mutFlipBit", wraps=tools.mutFlipBit) as mutate:
        result = ga.run_genetic(ps, population_size=10, generations=5, cx_prob=1, mutation_prob=1)
        assert evaluator.call_count == result["evaluations"] == 60
        assert select.call_count == 5 and mate.call_count == 25 and mutate.call_count == 50
        for generation, row in enumerate(result["logbook"]):
            calls = evaluator.call_args_list[generation*10:(generation+1)*10]
            scores = [evaluate(call.args[0], ps)[0] for call in calls]
            assert row["min"] == min(scores)
            assert row["max"] == max(scores)
            assert row["avg"] == pytest.approx(sum(scores)/10)
        assert result["best_fitness"] == max(row["max"] for row in result["logbook"])
        assert result["best_fitness"] == evaluate(result["best_individual"], ps)[0]


def test_seed_reproducibility_and_feasibility():
    ps = catalog()
    for seed in range(10):
        a = ga.run_genetic(ps, population_size=20, generations=10, seed=seed)
        b = ga.run_genetic(ps, population_size=20, generations=10, seed=seed)
        assert a["best_individual"] == b["best_individual"] and a["logbook"] == b["logbook"]
        assert a["summary"]["cost"] <= 3000 and a["summary"]["count"] <= 8
        r = run_random(ps, evaluations=a["evaluations"], seed=seed)
        r2 = run_random(ps, evaluations=a["evaluations"], seed=seed)
        assert r["best_individual"] == r2["best_individual"]
        assert r["summary"]["cost"] <= 3000 and r["summary"]["count"] <= 8


def test_plot_uses_best_results_and_sample_sd(tmp_path):
    rows = [{"value": 1, "best_fitness": x, "random_best_fitness": 0,
             "population_mean_fitness": -999} for x in (2, 4)]
    with patch("visualization.plt.errorbar", wraps=visualization.plt.errorbar) as plot:
        plot_experiment(rows, "value", "generations", tmp_path / "plot.png")
    assert plot.call_args_list[0].args[1] == [3]
    assert plot.call_args_list[0].kwargs["yerr"] == pytest.approx([2**0.5])


def test_dataset_optimum_certificate():
    ps = catalog()
    top = sorted(ps, key=lambda p: p.benefit, reverse=True)[:8]
    assert sum(p.promotion_cost for p in top) == 1650
    assert sum(p.benefit for p in top) == 11074
    assert solve_exact(ps)["best_fitness"] == 11074


def test_both_methods_use_custom_limits_and_leave_random_state():
    ps = catalog()
    state = random.getstate()
    a = ga.run_genetic(ps, population_size=15, generations=8, budget=300, max_products=2)
    b = run_random(ps, evaluations=a["evaluations"], budget=300, max_products=2)
    assert random.getstate() == state
    for result in (a, b):
        assert 0 < result["summary"]["cost"] <= 300
        assert 0 < result["summary"]["count"] <= 2
        assert result["best_fitness"] == evaluate(result["best_individual"], ps, 300, 2)[0]
    assert a["evaluations"] == b["evaluations"]


def test_empty_selection_beats_all_unprofitable_products():
    products = [Product(str(i), "Bez zapasu", 10, 10, 20, 0) for i in range(30)]
    for result in (ga.run_genetic(products, population_size=5, generations=0),
                   run_random(products, evaluations=5)):
        assert result["best_individual"] == [0] * len(products)
        assert result["best_fitness"] == 0
        assert result["evaluations"] == 5
