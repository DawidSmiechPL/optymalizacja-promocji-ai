# Optymalizacja promocji w sklepie internetowym

Projekt przygotowany w ramach zajęć na studiach informatycznych.

Program konsolowy w Pythonie wybiera do 8 produktów do promocji przy budżecie
3000 zł. Maksymalizuje sumę modelowanych korzyści ze sprzedaży po odjęciu
kosztów promocji. Algorytm genetyczny wykorzystuje DEAP. Punktem odniesienia
jest losowanie zestawów z tym samym mechanizmem naprawy ograniczeń.

Na dołączonym katalogu 30 fikcyjnych produktów obie metody osiągnęły
optimum 11 074 zł. Zestaw obejmuje 8 produktów i kosztuje 1650 zł.

![Najlepszy, średni i najgorszy fitness populacji w kolejnych generacjach](results/fitness_generations.png)

## Uruchomienie

Wymagany jest Python 3.11 lub nowszy. Uruchomienie sprawdzono na Pythonie 3.12.
Polecenia wykonaj w katalogu zawierającym `main.py`.

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### Linux i macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

`main.py` wypisuje produkty, koszt, fitness i budżet ocen obu metod dla ziarna
42. Zapisuje porównanie i przebieg fitness w `results/`.

## Eksperymenty i testy

Poniższe polecenia korzystają z interpretera utworzonego środowiska. Wybierz
`.\.venv\Scripts\python.exe` w PowerShell albo `.venv/bin/python` na Linuksie
lub macOS w miejscu `python`.

```text
python -m pip install -r requirements-dev.txt
python experiments.py
python -m pytest -q
python tests/verify_results.py
```

`experiments.py` wykonuje po 10 par przebiegów w każdej z 9 grup
z trzech serii. Zmienia liczbę generacji (50, 100, 200), wielkość populacji
(50, 100, 200) i prawdopodobieństwo mutacji osobnika (0,05, 0,10, 0,20).
Ustawienie bazowe występuje w każdej serii. Do każdego przebiegu GA dopasowuje
losowanie o identycznej liczbie wywołań funkcji fitness. Ziarna 1000–1009
powtarzają się między ustawieniami.

| Plik | Zawartość |
| --- | --- |
| `results/experiments.csv` | 90 par wyników z ziarnami, najlepszymi wynikami, ocenami ostatniej populacji, budżetami ocen i czasami |
| `results/experiments_summary.csv` | Średnie i próbne odchylenia standardowe dla 9 grup |
| `results/generations.png`, `population_size.png`, `mutation_prob.png` | Wykresy średniego najlepszego fitness obu metod ± SD |

Po ponownym uruchomieniu skrypty zapisują wykresy i pomiary do `results/`.
Czasy wykonania zależą od sprzętu i obciążenia. Skrypt weryfikacyjny sprawdza
CSV oraz wykresy i ponownie uruchamia krótszy eksperyment opisany poniżej.
`python tests/verify_results.py --replay` odtwarza też serię bazową. Przy
porównywaniu CSV skrypt pomija czasy, które zmieniają się między uruchomieniami.

## Eksperyment z budżetem 1200 zł

W wariancie bazowym osiem najdroższych promocji kosztuje 1880 zł, więc limit
3000 zł jest spełniony przez każdy zestaw mieszczący się w ośmiu miejscach.
Przy budżecie 1200 zł koszt ma wpływ na wybór produktów. Programowanie
dynamiczne wyznaczyło dokładne optimum **9980 zł** przy koszcie 1200 zł.

```text
python experiments.py --budget 1200 --max-products 8
```

Populacja liczy 25 osobników. Dla 2, 7 i 20 generacji program wykonuje
po 10 par przebiegów ze wspólnymi ziarnami 1000–1009. W każdej parze
losowanie otrzymało tyle samo wywołań oceny, ile wykonał GA. Luka to różnica
między optimum a najlepszym wynikiem z przebiegu.

| Generacje | Średnia liczba ocen na metodę | Średnia luka GA [zł] | Średnia luka losowania [zł] |
| ---: | ---: | ---: | ---: |
| 2 | 66,0 | 393,4 | 748,4 |
| 7 | 169,0 | 153,7 | 571,8 |
| 20 | 436,6 | 130,9 | 432,2 |

Przy 20 generacjach GA trafił w optimum w dwóch z dziesięciu prób. Dane
i wykres z odchyleniami standardowymi są w [results/limited_budget/](results/limited_budget/).
Przy sprawdzaniu innego budżetu `--output-dir` pozwala zapisać osobną serię.
Obie funkcje `run_genetic` i `run_random` przyjmują też argumenty
`budget` i `max_products`.

## Dane i model

Plik `data/products.csv` używa kodowania UTF-8 i przecinków jako separatorów
kolumn. `id` musi być unikalne, a `name` uzupełnione. Marżę `unit_margin`
i koszt `promotion_cost` podajemy w złotych. `forecast_sales` i `stock` to
całkowite liczby sztuk. Liczby ułamkowe zapisuje się z kropką.

Jeden bit chromosomu odpowiada jednemu produktowi. Dla każdej wybranej pozycji
program liczy `marża × min(przewidywana sprzedaż, stan) − koszt promocji`.
Naprawa najpierw zmniejsza liczbę pozycji, usuwając te o najmniejszej
korzyści. Przy nadwyżce kosztu usuwa płatne pozycje o najmniejszej korzyści
na złoty promocji. Kwoty przy sprawdzaniu budżetu program sumuje dziesiętnie.
Obie metody dopuszczają pusty zestaw o wartości 0 zł. Kary w `evaluate`
dotyczą zestawów podanych bezpośrednio do oceny z przekroczonym limitem.
Sprzedaż i koszty w przykładowym katalogu są syntetyczne. Model zakłada je na
wejściu, więc wynik należy odczytywać jako ocenę zestawu w ramach tych założeń.
