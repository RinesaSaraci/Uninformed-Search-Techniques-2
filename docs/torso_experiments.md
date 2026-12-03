# Rezultatet e eksperimenteve – Torso Decompositions

Gjeneruar nga `scripts/torso_benchmark.py`. HV = hypervolume zyrtar (pika e referencës (n, n)), score zyrtar = −HV. Çdo algoritëm ka të njëjtin buxhet vlerësimesh.

## Skenari A: `easy` (n = 1357), zgjidhja fillestare `random`, 1500 vlerësime, seed-e [1, 2, 3, 4, 5]

| Algoritmi | HV mesatar | Devijimi std | Më i miri | Më i keqi | HV / n² | Gjerësia në t=0 (mes.) | Koha reale (s) | Koha CPU (s) | Iteracione | Vlerësime | Të vlefshme | > 500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hill Climbing (stokastik, me rinisje) | 1,790,214.4 | 2,292.2 | 1,793,786 | 1,786,864 | 0.97218 | 41.4 | 16.5 | 16.1 | 1499 | 1500 | 1500 | 0 |
| Simulated Annealing | 1,782,917.2 | 7,779.0 | 1,793,417 | 1,769,481 | 0.96821 | 48.0 | 19.5 | 19.1 | 1479 | 1500 | 1500 | 0 |
| Tabu Search | 1,775,171.4 | 8,238.1 | 1,784,725 | 1,761,848 | 0.96401 | 52.2 | 20.6 | 20.3 | 150 | 1500 | 1500 | 0 |
| Genetic Algorithm | 1,786,442.6 | 1,138.3 | 1,788,394 | 1,784,917 | 0.97013 | 45.4 | 16.5 | 16.3 | 105 | 1500 | 1500 | 0 |

Për çdo ekzekutim (HV):

| Algoritmi | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 |
|---|---|---|---|---|---|
| HC | 1,791,128 | 1,786,864 | 1,793,786 | 1,790,284 | 1,789,010 |
| SA | 1,782,872 | 1,769,481 | 1,782,492 | 1,793,417 | 1,786,324 |
| TS | 1,772,161 | 1,761,848 | 1,774,174 | 1,784,725 | 1,782,949 |
| GA | 1,786,690 | 1,786,273 | 1,784,917 | 1,788,394 | 1,785,939 |

![Konvergjenca skenari A](img/torso_A_easy_random.png)

_Koha totale e skenarit: 365 s._

## Skenari B: `easy` (n = 1357), zgjidhja fillestare `min_degree`, 1500 vlerësime, seed-e [1, 2, 3, 4, 5]

| Algoritmi | HV mesatar | Devijimi std | Më i miri | Më i keqi | HV / n² | Gjerësia në t=0 (mes.) | Koha reale (s) | Koha CPU (s) | Iteracione | Vlerësime | Të vlefshme | > 500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hill Climbing (stokastik, me rinisje) | 1,814,539.0 | 22.5 | 1,814,584 | 1,814,527 | 0.98539 | 20.0 | 7.0 | 6.9 | 1498 | 1500 | 1500 | 0 |
| Simulated Annealing | 1,814,536.2 | 16.7 | 1,814,562 | 1,814,518 | 0.98538 | 20.0 | 8.9 | 8.9 | 1479 | 1500 | 1500 | 0 |
| Tabu Search | 1,814,526.8 | 2.9 | 1,814,530 | 1,814,523 | 0.98538 | 20.0 | 6.8 | 6.7 | 150 | 1500 | 1500 | 0 |
| Genetic Algorithm | 1,815,138.0 | 526.6 | 1,816,177 | 1,814,727 | 0.98571 | 19.8 | 7.1 | 7.0 | 105 | 1500 | 1500 | 0 |

Për çdo ekzekutim (HV):

| Algoritmi | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 |
|---|---|---|---|---|---|
| HC | 1,814,584 | 1,814,530 | 1,814,527 | 1,814,527 | 1,814,527 |
| SA | 1,814,518 | 1,814,518 | 1,814,562 | 1,814,544 | 1,814,539 |
| TS | 1,814,530 | 1,814,523 | 1,814,527 | 1,814,524 | 1,814,530 |
| GA | 1,814,865 | 1,814,948 | 1,814,973 | 1,814,727 | 1,816,177 |

![Konvergjenca skenari B](img/torso_B_easy_min_degree.png)

_Koha totale e skenarit: 149 s._

## Skenari C: `medium` (n = 1399), zgjidhja fillestare `min_degree`, 400 vlerësime, seed-e [1, 2, 3]

| Algoritmi | HV mesatar | Devijimi std | Më i miri | Më i keqi | HV / n² | Gjerësia në t=0 (mes.) | Koha reale (s) | Koha CPU (s) | Iteracione | Vlerësime | Të vlefshme | > 500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hill Climbing (stokastik, me rinisje) | 1,597,391.7 | 42.6 | 1,597,441 | 1,597,337 | 0.81616 | 285.0 | 19.7 | 19.5 | 398 | 400 | 400 | 0 |
| Simulated Annealing | 1,597,381.0 | 62.2 | 1,597,469 | 1,597,337 | 0.81616 | 285.0 | 23.9 | 23.8 | 379 | 400 | 398 | 2 |
| Tabu Search | 1,597,372.3 | 50.0 | 1,597,443 | 1,597,337 | 0.81615 | 285.0 | 16.6 | 16.5 | 40 | 400 | 400 | 0 |
| Genetic Algorithm | 1,609,258.0 | 3,220.7 | 1,613,212 | 1,605,323 | 0.82222 | 274.7 | 18.8 | 18.7 | 27 | 400 | 400 | 0 |

Për çdo ekzekutim (HV):

| Algoritmi | seed 1 | seed 2 | seed 3 |
|---|---|---|---|
| HC | 1,597,441 | 1,597,337 | 1,597,397 |
| SA | 1,597,337 | 1,597,337 | 1,597,469 |
| TS | 1,597,443 | 1,597,337 | 1,597,337 |
| GA | 1,613,212 | 1,609,239 | 1,605,323 |

![Konvergjenca skenari C](img/torso_C_medium_min_degree.png)

_Koha totale e skenarit: 237 s._

## Skenari D: `hard` (n = 2426), zgjidhja fillestare `min_degree`, 60 vlerësime, seed-e [1, 2]

| Algoritmi | HV mesatar | Devijimi std | Më i miri | Më i keqi | HV / n² | Gjerësia në t=0 (mes.) | Koha reale (s) | Koha CPU (s) | Iteracione | Vlerësime | Të vlefshme | > 500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hill Climbing (stokastik, me rinisje) | 4,802,419.0 | 2,038.0 | 4,804,457 | 4,800,381 | 0.81598 | 499.0 | 11.7 | 11.5 | 59 | 60 | 54 | 6 |
| Simulated Annealing | 4,798,299.0 | 68.0 | 4,798,367 | 4,798,231 | 0.81528 | 499.0 | 11.6 | 11.5 | 39 | 60 | 54 | 6 |
| Tabu Search | 4,799,109.5 | 1,087.5 | 4,800,197 | 4,798,022 | 0.81542 | 499.0 | 11.5 | 11.4 | 6 | 60 | 56 | 4 |
| Genetic Algorithm | 4,799,622.5 | 127.5 | 4,799,750 | 4,799,495 | 0.81550 | 499.0 | 19.6 | 19.5 | 3 | 60 | 52 | 8 |

Për çdo ekzekutim (HV):

| Algoritmi | seed 1 | seed 2 |
|---|---|---|
| HC | 4,800,381 | 4,804,457 |
| SA | 4,798,231 | 4,798,367 |
| TS | 4,798,022 | 4,800,197 |
| GA | 4,799,495 | 4,799,750 |

![Konvergjenca skenari D](img/torso_D_hard_min_degree.png)

_Koha totale e skenarit: 109 s._
