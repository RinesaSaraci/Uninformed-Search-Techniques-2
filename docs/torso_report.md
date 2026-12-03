# Moduli 4 – Torso Decompositions (ESA SpOC-3) me metaheuristika

Tabelat e plota janë te [torso_experiments.md](torso_experiments.md), të gjeneruara nga
`scripts/torso_benchmark.py`. Eksperimenti i kontrollit u gjenerua nga `scripts/torso_control.py`.
Mjedisi: Python 3.14, Windows 11, një bërthamë CPU për ekzekutim.

## 1. Hulumtimi: problemi zyrtar

Burimet:
- README zyrtare: <https://github.com/esa/SpOC3>, `Challenge 1 Torso Decompositions/README.md`;
- kodi zyrtar i vlerësimit `graph_torso_udp`, i lidhur nga mirëmbajtësit në
  <https://github.com/esa/SpOC3/discussions/9>;
- faqja e sfidës <https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About>. Kjo faqe ngarkohet
  me JavaScript, prandaj përkufizimi u mor nga dy burimet e mësipërme.

| Pyetja | Përgjigjja nga specifikimi |
|---|---|
| **Inputi** | graf i lidhur, i padrejtuar, nyjet `0..n−1`, listë brinjësh `.gr`. Instancat: easy (n = 1357, m = 2280), medium (n = 1399, m = 13799), hard (n = 2426, m = 253895). |
| **Zgjidhja** | `x = [p₁…pₙ, t]`: permutacion i nyjeve dhe prag `t ∈ {0..n−1}` |
| **Torso** | `n − t` nyjet e fundit të permutacionit |
| **Eliminimi** | për çdo nyje sipas radhës: shkalla `d` = fqinjët aktualë; fqinjët lidhen në klikë (fill edges); nyja hiqet |
| **Gjerësia** | `max d` ndër nyjet e torso-s. Nëse ndonjë `d > 500` kudo në permutacion, gjerësia = 501. |
| **Objektivat** | dy, të dy për minimizim: `[gjerësia, t]` (torso e madhe, gjerësi e vogël) |
| **Vlerësimi** | deri në 20 vektorë. HV i pikave me pikë reference `(n, n)`. Score-i = `−HV`. |
| **Zgjidhje valide** | gjatësia `n + 1`, permutacion pa përsëritje, `0 ≤ t ≤ n−1`, ≤ 20 vektorë |

Vlerësuesi ynë me bitset krahasohet në teste me një përkthim fjalë-për-fjalë të `_perm2fitness` zyrtar
(në grafe të rastit dhe në instancën easy). Ai riprodhon edhe shembullin e README-së: torso me madhësi 4
dhe gjerësi 2. Formati zyrtar i dorëzimit JSON implementohet si për eksport, ashtu edhe për import.

## 2. Modelimi

**Vëzhgimi kyç.** Një eliminim jep `dᵢ` për çdo pozicion. Prandaj gjerësia për çdo prag është
`W(t) = max_{i≥t} dᵢ`. Kërkimi bëhet mbi permutacione, ndërsa pragjet zgjidhen optimalisht.

**Përbërësit e kërkimit:**
- **Funksioni objektiv për kërkimin:** `F(π) = HV*(π) / n²`, ku `HV*` është HV maksimal i ≤ 20 pikave nga
  shkallët e `π`. Nënbashkësia optimale gjendet me programim dinamik të saktë `O(20·m²)`.
- **Tie-break leksikografik:** termi `Σdᵢ²` është i shkallëzuar që të jetë `< 1/n²`. Nuk e ndryshon kurrë
  renditjen sipas HV-së.
- **Arkivi jo-i-dominuar:** mban pikat e të gjitha permutacioneve. Dorëzimi final = nënbashkësia optimale ≤ 20.
- **Zgjidhja fillestare:** min-degree, min-degree me barazime të rastit, ose permutacion i rastit.
- **Operatorët e fqinjësisë:** `swap`, `insert`, `reverse` (≤ 30), dhe `guided` (nyje e zgjedhur me
  probabilitet ∝ (d+1)²).
- **Kriteri i ndalimit:** i njëjti buxhet vlerësimesh për të gjitha algoritmet, plus kufi kohor opsional.

## 3. Algoritmet (parametrat e paracaktuar)

| Algoritmi | Parametrat | Shmangia e optimumeve lokale |
|---|---|---|
| Hill Climbing stokastik | lëvizje të barabarta = po, durimi 150, rinisje me 8 lëvizje | lëvizje anash + rinisje nga zgjidhja më e mirë e çrregulluar |
| Simulated Annealing | p₀ = 0.4, T_f/T₀ = 10⁻³, 20 mostra kalibrimi | pranim Metropolis `exp(Δ/T)`, ftohje gjeometrike |
| Tabu Search | K = 10 kandidatë/iteracion, tenure 15 | nyjet e lëvizura janë tabu; aspiratë për rekord të ri |
| Genetic Algorithm | popullata 16, elita 2, turne 3, p_c = 0.8, p_m = 0.6 | diversiteti i popullatës, kryqëzim OX |

## 4. Eksperimentet

Katër skenarë me të njëjtin buxhet vlerësimesh për të gjitha algoritmet. HV është mesatarja ± devijimi
standard mbi seed-et (më i madh = më mirë).

| Skenari | HC | SA | Tabu | GA |
|---|---|---|---|---|
| **A** easy, fillim i rastit, 1500 vl., 5 seed-e | **1 790 214 ± 2 292** | 1 782 917 ± 7 779 | 1 775 171 ± 8 238 | 1 786 443 ± **1 138** |
| **B** easy, min-degree, 1500 vl., 5 seed-e | 1 814 539 ± 23 | 1 814 536 ± 17 | 1 814 527 ± **3** | **1 815 138** ± 527 |
| **C** medium, min-degree, 400 vl., 3 seed-e | 1 597 392 ± 43 | 1 597 381 ± 62 | 1 597 372 ± 50 | **1 609 258** ± 3 221 |
| **D** hard, min-degree, 60 vl., 2 seed-e | **4 802 419** ± 2 038 | 4 798 299 ± **68** | 4 799 110 ± 1 088 | 4 799 623 ± 128 |

Gjerësia mesatare për torso të plotë (t = 0):

| Skenari | HC | SA | Tabu | GA |
|---|---|---|---|---|
| A | 41.4 | 48.0 | 52.2 | 45.4 |
| B | 20 | 20 | 20 | 19.8 |
| C | 285 | 285 | 285 | 274.7 |
| D | 499 | 499 | 499 | 499 |

Fillimi nga permutacion i rastit ka gjerësi 199 te easy.

Koha CPU mesatare për ekzekutim (s):

| Skenari | HC | SA | Tabu | GA |
|---|---|---|---|---|
| A | 16.1 | 19.1 | 20.3 | 16.3 |
| B | 6.9 | 8.9 | 6.7 | 7.0 |
| C | 19.5 | 23.8 | 16.5 | 18.7 |
| D | 11.5 | 11.5 | 11.4 | 19.5 |

Iteracionet ndryshojnë sipas algoritmit (HC/SA ≈ 1 vlerësim për iteracion, Tabu 10, GA 14), ndërsa
vlerësimet janë të barabarta.

**Zgjidhjet e vlefshme:**
- të gjitha vektorët e dorëzuar kalojnë kontrollin zyrtar;
- te medium, 2 nga 400 permutacionet e vlerësuara nga SA kaluan 500 (u penalizuan me 501);
- te hard u penalizuan 4–8 nga 60 permutacione, sepse shkalla maksimale e grafit është 538 > 500.

**Riprodhueshmëria:** e gjithë suita u ekzekutua dy herë, dhe të 56 vlerat HV ishin identike.
Ekzekutimi i parë u ndërpre nga gjumi i kompjuterit; prandaj në raport janë vetëm kohët e
ekzekutimit të dytë (koha reale ≈ koha CPU).

**Grafikët e konvergjencës** (mesatarja ± std):

![A](img/torso_A_easy_random.png)
![B](img/torso_B_easy_min_degree.png)
![C](img/torso_C_medium_min_degree.png)
![D](img/torso_D_hard_min_degree.png)

### Eksperimenti i kontrollit

Në grafikun C, GA është tashmë në ≈ 0.822 menjëherë pas inicializimit dhe pastaj pothuajse nuk ndryshon.
Hipoteza: avantazhi vjen nga popullata fillestare (min-degree me barazime të rastit), jo nga evolucioni.
Për ta testuar, u vlerësuan vetëm konstruksione të tilla, pa asnjë kërkim lokal, me të njëjtin buxhet
vlerësimesh:

| Instanca | Multi-start min-degree (HV) | Gjerësia t=0 | CPU (s) | GA (HV mes.) | GA CPU (s) |
|---|---|---|---|---|---|
| easy (1500 vl., 5 seed-e) | 1 815 856 (i njëjtë për të 5) | 19 | ≈ 22 | 1 815 138 | 7.0 |
| medium (400 vl., 3 seed-e) | 1 614 353 / 1 617 782 / 1 617 782 | 270 / 267 / 267 | ≈ 59 | 1 609 258 | 18.7 |

Hipoteza konfirmohet. Me të njëjtin numër vlerësimesh, multi-start-i i kalon të katër metaheuristikat,
përveç ekzekutimit më të mirë të GA te easy (1 816 177). Por ai kushton 3× më shumë CPU, sepse çdo
konstruksion min-degree kushton më shumë se një vlerësim.

## 5. Përfundimet

Përfundimet bazohen vetëm në instancat dhe buxhetet e testuara. Ato nuk janë pretendime të përgjithshme.

- **Rezultatet më të mira:**
  - **GA** ishte i pari kur nisej nga min-degree (B, C). Te medium e uli gjerësinë mesatarisht nga 285 në
    274.7 (+11 900 HV). Eksperimenti i kontrollit tregon se ky avantazh vjen kryesisht nga popullata
    fillestare e larmishme.
  - **HC** ishte i pari kur nisej nga zgjidhje e rastit (A), ku kërkimi duhet të bëjë vetë punën: gjerësia
    ra nga 199 në 41.
  - Te hard (D), HC kishte mesataren më të lartë, por vetëm me 2 seed-e dhe 60 vlerësime. Kjo është
    evidencë e dobët.
- **Më i shpejti:** kostoja dominohet nga vlerësimi, prandaj me të njëjtin buxhet kohët janë të afërta.
  - Tabu (B, C) dhe HC (A) ishin pak më të shpejtët.
  - SA ishte më i ngadalti te B dhe C, Tabu te A, dhe GA te D (19.5 s kundrejt ≈ 11.5 s).
  - Shpjegim i mundshëm, i pamatur veçmas: koha e vlerësimit rritet me fill-in-in e permutacionit. SA pranon
    zgjidhje më të këqija, dhe kryqëzimi OX prodhon pasardhës më të çrregullt. Te hard, GA pati edhe më
    shumë permutacione mbi 500 (8 nga 60).
- **Më stabili:**
  - GA te A (std 1 138 kundrejt 2 292–8 238).
  - Tabu te B (std 3) dhe SA te D (std 68). Këtu stabiliteti vjen nga fakti që pothuajse nuk lëvizën nga
    zgjidhja fillestare, prandaj nuk duhet lexuar si cilësi.
  - GA te C kishte variancën më të madhe (3 221), por edhe ekzekutimi i tij më i keq ishte më i mirë se
    çdo ekzekutim i algoritmeve të tjera.
- **Kufizimet:**
  - **HC:** ngec në pllajat e mëdha të HV-së (shumë lëvizje nuk e ndryshojnë gjerësinë maksimale); rinisjet
    ndihmojnë pak.
  - **SA:** me p₀ = 0.4, në pllaja pranon shumë përkeqësime dhe zgjidhja aktuale largohet nga më e mira
    (grafiku i konvergjencës). Arkivi e ruan më të mirën, por kërkimi humbet buxhet. Kërkon kalibrim
    sipas instancës.
  - **Tabu:** K = 10 vlerësime për iteracion jep pak iteracione (40 te medium); tenure duhet përshtatur me
    madhësinë e grafit.
  - **GA:** OX mund të prishë strukturën e renditjes; evolucioni solli pak përmirësim pas inicializimit
    brenda buxhetit të testuar.
  - **Të gjitha metodat:**
    - lëvizjet e vetme rrallë e ulin gjerësinë maksimale, sepse shumë nyje të bërthamës kanë shkallë afër
      maksimumit;
    - buxhetet ishin të vogla (vlerësimi kushton 3–150 ms në Python), me vlerësim të plotë për çdo fqinj;
    - asnjëra metodë nuk vërteton optimalitetin.
- **Drejtimi i sugjeruar** (nga rezultatet): konstruksione të larmishme (min-degree me barazime të rastit)
  të kombinuara me kërkim lokal, si edhe vlerësim inkremental që do të lejonte buxhete shumë më të mëdha.
