# Moduli 1 – Blocked N-Queens me A*: rezultatet eksperimentale

Shifrat u prodhuan me `python scripts/nqueens_benchmark.py` (Python 3.14, Windows 11).
Numri i nyjeve është determinist; koha në ms ndryshon pak nga një ekzekutim në tjetrin.
Buxheti: 200 000 zgjerime / 15 s për ekzekutim. Asnjë ekzekutim nuk e arriti kufirin.

## 1. Formulimi (përmbledhje)

- **Gjendja:** vendosje pa konflikte në rreshtat `0..k-1`. **Fillimi:** tabelë bosh.
- **Veprimi:** vendos mbretëreshë në rreshtin `k` në një qelizë të pabllokuar dhe të pasulmuar. **Kostoja:** 1.
- **Qëllimi:** `k = N`. Pra `g(n) = k`, dhe `h*(n) = N − k` nëse gjendja mund të plotësohet, `∞` nëse është rrugë qorre.
- Çdo zgjidhje kushton saktësisht `N`. Prandaj heuristika nuk ndikon në cilësinë e zgjidhjes;
  ndikon vetëm në **sasinë e kërkimit**.

## 2. Heuristikat

| | Formula | Admissible | Consistent | Argumenti |
|---|---|---|---|---|
| H1 | `N − k` | po | po | barazohet me `h*` në gjendjet e plotësueshme; `h(n) = 1 + h(n')` |
| H2 | `Σ_r (N − a_r)` | jo | jo | kundërshembull: 4×4, mbretëresha në (1,2) → `h₂ = 6 > h* = 3` |
| H3 | `(N−k) + (N − min_r a_r)`, `∞` nëse ndonjë `a_r = 0` | jo | jo | e njëjta gjendje → `h₃ = 6 > 3` |
| **H4** | `N − k`, ose `∞` nëse nuk ka përputhje të plotë rresht→kolonë | **po** | **po** | relaksim: hiqen vetëm diagonalet ndërmjet mbretëreshave të ardhshme |

## 3. Krahasimi në suitën e testimit (✔ ka zgjidhje, ∅ u vërtetua pa zgjidhje)

| Instanca | N | Bllokime | H1 zgjer. / ms | H2 zgjer. / ms | H3 zgjer. / ms | H4 zgjer. / ms |
|---|---|---|---|---|---|---|
| Shembulli zyrtar ASP (N = 4) | 4 | 3 | ✔ 7 / 0.1 | ✔ 4 / 0.0 | ✔ 6 / 0.0 | ✔ 5 / 0.1 |
| 8 × 8 pa qeliza të bllokuara | 8 | 0 | ✔ 113 / 0.4 | ✔ 97 / 1.0 | ✔ 244 / 5.0 | ✔ 40 / 0.6 |
| 10 × 10 me qeliza të bllokuara (seed 7) | 10 | 20 | ✔ 372 / 2.3 | ✔ 133 / 1.5 | ✔ 527 / 7.0 | ✔ 118 / 4.4 |
| 3 × 3 pa zgjidhje | 3 | 0 | ∅ 6 / 0.1 | ∅ 6 / 0.0 | ∅ 3 / 0.0 | ∅ 3 / 0.0 |
| 4 × 4 pa zgjidhje (2 qeliza) | 4 | 2 | ∅ 9 / 0.0 | ∅ 9 / 0.1 | ∅ 5 / 0.0 | ∅ 5 / 0.1 |
| 6 × 6 pa zgjidhje (4 qeliza) | 6 | 4 | ∅ 69 / 0.6 | ∅ 69 / 1.0 | ∅ 37 / 0.5 | ∅ 31 / 0.7 |
| 8 × 8 pa zgjidhje (kolonë e bllokuar) | 8 | 8 | ∅ 722 / 3.1 | ∅ 722 / 3.7 | ∅ 293 / 4.1 | ∅ 0 / 0.0 |
| 6×6 bosh | 6 | 0 | ✔ 31 / 0.3 | ✔ 28 / 0.3 | ✔ 29 / 0.4 | ✔ 16 / 0.2 |
| 10×10 bosh | 10 | 0 | ✔ 102 / 0.5 | ✔ 379 / 4.5 | ✔ 3,569 / 63.5 | ✔ 45 / 0.9 |
| 12×12 bosh | 12 | 0 | ✔ 261 / 1.0 | ✔ 856 / 24.5 | ✔ 74,284 / 1579.1 | ✔ 78 / 4.4 |
| 8×8 15% (seed 1, e zgjidhshme) | 8 | 10 | ✔ 92 / 0.9 | ✔ 67 / 1.3 | ✔ 98 / 2.2 | ✔ 28 / 0.8 |
| 10×10 15% (seed 2, e zgjidhshme) | 10 | 15 | ✔ 107 / 0.8 | ✔ 59 / 3.2 | ✔ 1,161 / 22.4 | ✔ 27 / 1.2 |
| 12×12 20% (seed 3, e zgjidhshme) | 12 | 29 | ✔ 719 / 8.0 | ✔ 151 / 7.2 | ✔ 13,282 / 312.9 | ✔ 124 / 2.9 |
| 14×14 20% (seed 4, e zgjidhshme) | 14 | 39 | ✔ 534 / 2.0 | ✔ 392 / 10.3 | ✔ 93,448 / 5015.6 | ✔ 139 / 13.6 |
| 8×8 30% (seed 11, pa garanci) | 8 | 19 | ✔ 53 / 1.4 | ✔ 25 / 1.2 | ✔ 35 / 2.0 | ✔ 14 / 1.1 |
| 10×10 30% (seed 12, pa garanci) | 10 | 30 | ✔ 489 / 12.4 | ✔ 74 / 3.3 | ✔ 191 / 15.1 | ✔ 154 / 15.9 |
| 10×10 35% (seed 13, pa garanci) | 10 | 35 | ✔ 946 / 21.4 | ✔ 32 / 1.7 | ✔ 135 / 10.6 | ✔ 125 / 12.6 |

(Instanca "8×8 bosh" e suitës është identike me shembullin "8 × 8 pa qeliza të bllokuara" dhe nuk përsëritet këtu.)

| Heuristika | Zgjidhur | Zgjerime gjithsej | Koha gjithsej (ms) | Më pak zgjerime (instanca, nga 18) |
|---|---|---|---|---|
| H1 | 18/18 | 4,745 | 55.7 | 0 |
| H2 | 18/18 | 3,200 | 67.4 | 3 |
| H3 | 18/18 | 187,591 | 7042.9 | 2 |
| **H4** | 18/18 | **992** | 60.1 | **15** |

Barazimet numërohen për secilën heuristikë të barabartë, prandaj shuma e kolonës së fundit mund të kalojë 18.

## 4. Verifikimi empirik kundrejt h* të saktë

Për çdo gjendje të arritshme llogaritet `h*` me enumerim të plotë, pastaj krahasohet me çdo heuristikë.

| Instanca | H | Gjendje | Rrugë qorre | Qorre të njohura (h=∞) | Shkelje adm. | Mbivlerësim maks. | Shkelje cons. |
|---|---|---|---|---|---|---|---|
| 8×8 bosh | H1 | 2,057 | 1,506 | 0 (0%) | 0 | 0 | 0 |
| 8×8 bosh | H2 | 2,057 | 1,506 | 0 (0%) | 458 | 21 | 1,560 |
| 8×8 bosh | H3 | 2,057 | 1,506 | 892 (59%) | 458 | 7 | 102 |
| 8×8 bosh | H4 | 2,057 | 1,506 | 1,048 (70%) | 0 | 0 | 0 |
| 10×10 20% (seed 7) | H1 | 7,167 | 6,476 | 0 (0%) | 0 | 0 | 0 |
| 10×10 20% (seed 7) | H2 | 7,167 | 6,476 | 0 (0%) | 602 | 38 | 6,091 |
| 10×10 20% (seed 7) | H3 | 7,167 | 6,476 | 4,044 (62%) | 602 | 9 | 101 |
| 10×10 20% (seed 7) | H4 | 7,167 | 6,476 | 4,792 (74%) | 0 | 0 | 0 |
| 6×6 pa zgjidhje | H3 | 69 | 69 | 32 (46%) | 0 | 0 | 0 |
| 6×6 pa zgjidhje | H4 | 69 | 69 | 38 (55%) | 0 | 0 | 0 |

Asnjë heuristikë nuk kthen kurrë `∞` në një gjendje të plotësueshme (testi `test_no_heuristic_prunes_a_completable_state`).
Prandaj krasitja është e sigurt, dhe statusi "pa zgjidhje" është i vërtetuar për të katër heuristikat.

## 5. Analiza

1. **H1** është admissible dhe consistent, por e paditur. `f ≡ N` për çdo nyje, pra A\* udhëhiqet vetëm
   nga rregulli i barazimit (sillet si kërkim në thellësi). Nuk njeh asnjë rrugë qorre: në "kolonën e bllokuar"
   e eksploron të gjithë pemën (722 zgjerime) para se të vërtetojë që nuk ka zgjidhje.
2. **H2** e mbivlerëson `h*` (deri në 38 në 10×10). Megjithatë, si rregull renditjeje (*least-constraining value*),
   jep zgjerimet më të pakta në tabelat e dendura të rastit (10×10 me 30–35%). Ky avantazh nuk ka garanci,
   dhe në tabela bosh të mëdha përkeqësohet (856 kundrejt 261 për H1 në 12×12).
3. **H3** është më e keqja (187 591 zgjerime gjithsej). Termi `N − min a_r` rritet ndërsa thellohemi dhe rreshtat
   ngushtohen. Kjo e rrit `f` për nyjet e thella, dhe A\* kthehet vazhdimisht te nyjet e cekëta (sjellje afër BFS).
   Pjesa e saj e dobishme është vetëm testi "rresht pa qeliza" (`∞`), i cili është i saktë.
4. **Përfundimi kryesor:** meqë `h* ∈ {N−k, ∞}`, një heuristikë admissible **nuk mund** të japë vlerë më të madhe
   se `N−k` në një gjendje të plotësueshme. E vetmja mënyrë që ajo të jetë informative është të **njohë rrugët qorre**.
   H2/H3 fitojnë informacion duke shkelur admissibility; testi i H3 për rreshtin bosh tregon që njohja e rrugëve
   qorre është ajo që ndihmon realisht.

## 6. Heuristika e propozuar admissible – H4 (relaksimi me përputhje)

Hiqen vetëm kufizimet diagonale **ndërmjet mbretëreshave të ardhshme**. Ruhen bllokimet dhe sulmet nga
mbretëreshat e vendosura. Mbretëreshat e mbetura duhet atëherë të zënë rreshta dhe kolona të ndryshme në
qeliza të lira. Kjo kërkon një përputhje të plotë në grafin bipartit rreshtat-bosh × kolonat, të cilën e
kontrollon algoritmi i Kuhn-it.

**Admissibility.** Nëse `n` mund të plotësohet, vetë zgjidhja është një përputhje e plotë, pra `h₄(n) = N−k = h*(n)`.
Nëse `n` është qorre, `h*(n) = ∞ ≥ h₄(n)`. Pra `h₄` nuk e mbivlerëson kurrë koston minimale të mbetur.
Ajo kthen `∞` vetëm kur relaksimi nuk ka zgjidhje, dhe atëherë as problemi origjinal (më i kufizuar) nuk ka.

**Consistency.** Nëse `h₄(n')` është e fundme, përputhja `M'` e `n'` plus çifti `(k, c)` jep përputhje për `n`,
sepse qelizat e lira të `n'` janë nënbashkësi e atyre të `n` dhe kolona `c` nuk përdoret nga `M'`.
Pra `h₄(n) = 1 + h₄(n')`. Nëse `h₄(n') = ∞`, mosbarazimi vlen trivialisht.

**Dominimi.** `h₄ ≥ h₁` kudo. H4 përfshin testin e H3 për "rresht pa qeliza" (kushti i Hall-it për një rresht)
dhe kap edhe rastet që H3 nuk i sheh, si kolona e bllokuar (0 zgjerime) ose kushti i Hall-it për grupe rreshtash.

**Rezultati.** H4 ka më pak zgjerime në 15 nga 18 instanca dhe 992 zgjerime gjithsej (4.8× më pak se H1).
Njeh 70–74% të rrugëve qorre, ndërsa H3 njeh 59–62%. Nuk ka asnjë shkelje të admissibility ose consistency.

**Kufizimet e ndershme.**
- Llogaritja e `h₄` kushton `O(N³)` në rastin më të keq, kundrejt `O(1)` për H1. Prandaj fitimi në kohë është
  më i vogël se fitimi në nyje. Në tabelat e dendura 10×10 (30–35%), H4 është pak më e ngadaltë se H1 dhe H2.
- Relaksimi injoron diagonalet ndërmjet mbretëreshave të ardhshme, prandaj nuk i zbulon rrugët qorre që shkaktohen
  vetëm nga diagonalet. Shembull: "6×6 pa zgjidhje", ku H4 njeh 55% të rrugëve qorre dhe A\* zgjeron ende 31 nyje.
- Instancat pa zgjidhje nuk kanë asnjë gjendje të plotësueshme. Atje `h* = ∞` kudo dhe asnjë heuristikë nuk
  mund të shkelë admissibility; dallimi vjen vetëm nga krasitja.
