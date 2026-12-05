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
python experiments.py
python -m pytest -q
python tests/verify_results.py
```

`experiments.py` wykonuje po 10 par przebiegów dla każdego z 9 ustawień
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
pełną serię, oba ograniczenia, budżety ocen, agregaty i pięć wykresów.

## Dane i model

Plik `data/products.csv` używa kodowania UTF-8 i przecinków jako separatorów
kolumn. Wymaga unikalnych `id`, nazw `name`, marży `unit_margin` i kosztu
`promotion_cost` w złotych oraz całkowitych `forecast_sales` i `stock` w
sztukach. Liczby ułamkowe zapisuje się z kropką.

Jeden bit chromosomu odpowiada jednemu produktowi. Dla każdej wybranej pozycji
program liczy `marża × min(przewidywana sprzedaż, stan) − koszt promocji`.
Naprawa usuwa najmniej korzystne produkty do chwili spełnienia obu limitów.
Sprzedaż i koszty w przykładowym katalogu są syntetyczne. Model zakłada je na
wejściu, więc wynik należy odczytywać jako ocenę zestawu w ramach tych założeń.
