# Moduli 3 – Killer Sudoku si CSP: formulimi dhe rezultatet

Shifrat u prodhuan me `python scripts/killer_benchmark.py`. Mjedisi: Python 3.14, Windows 11.
Buxheti për çdo ekzekutim ishte 300 000 nyje ose 20 s. Numri i nyjeve, vendimeve, backtracking-ut dhe
eliminimeve është determinist. Koha ndryshon nga një ekzekutim në tjetrin (±30%); prandaj, kur
konfigurimi ndalet nga kufiri kohor, edhe numri i nyjeve ndryshon pak.

**Burimi i shembujve.** sudoku.com nuk ofron puzzle që mund të merren automatikisht. Prandaj të gjithë
shembujt e zgjidhshëm u krijuan nga gjeneratori i këtij projekti, me seed të fiksuar. Uniciteti i
zgjidhjes së tyre u vërtetua me kërkim të plotë dhe rikontrollohet në teste. Asnjëri nuk paraqitet si
puzzle zyrtar.

## 1. Modeli CSP

- **Variablat:** 81 qeliza `X_{r,c}`.
- **Domenet:** `{1..9}`, ose `{v}` për një numër fillestar. Ruhen si maska bitësh.
- **Kufizimet:**
  - 27 AllDifferent: 9 rreshta, 9 kolona, 9 kuti;
  - për çdo kafaz `K`: `Σ X = s_K` dhe AllDifferent(K);
  - kafazet nuk mbivendosen.

  Në formën binare kjo jep 810 mosbarazime të Sudoku-s, plus çiftet e kafazeve që nuk janë tashmë fqinjë.
- **Kriteri i përfundimit:** zgjidhje (81 vlera, pa shkelje), ose kërkimi shteron pa zgjidhje (vërtetim),
  ose arrihet kufiri (pa përfundim).

## 2. Teknikat e implementuara

Të gjitha janë kod i këtij projekti (`ai_solver/killer_sudoku/csp.py`). Secila ndizet veçmas.

| Teknika | Implementimi |
|---|---|
| Backtracking | rekursiv. Ndryshimet ruhen në një *trail* dhe rikthehen në backtracking. |
| MRV | variabla me më pak vlera të ligjshme. Pa inferencë, vlerat e ligjshme llogariten me kontroll konsistence. |
| Degree | numri i fqinjëve të pacaktuar në grafin e kufizimeve (rresht, kolonë, kuti, kafaz). Përdoret për barazimet e MRV. |
| LCV | vlerat renditen sipas numrit të opsioneve që u heqin fqinjëve të pacaktuar. |
| Forward Checking | vlera hiqet nga fqinjët. Kafazi kufizohet sipas shumës së mbetur: `w ∈ [R − max_{m−1}, R − min_{m−1}]`. Domen bosh do të thotë dështim. |
| Propagim (MAC) | deri në pikë fikse: AC për ≠ (eliminim i vlerave të vetme), GAC për çdo kafaz (kërkim mbështetjeje mbi tuplet), *hidden singles*. |

## 3. Krahasimi (✔ zgjidhje, ∅ u vërtetua pa zgjidhje, ⏱ kufiri u arrit)

**I lehtë** (43 kafaze, 1 numër fillestar)

| Konfigurimi | Statusi | Nyje | Vendime | Backtracking | Eliminime | Koha (ms) |
|---|---|---|---|---|---|---|
| Backtracking bazik | ✔ | 122,119 | 122,118 | 122,038 | 0 | 2,467.6 |
| BT + MRV | ✔ | 107 | 106 | 26 | 0 | 84.0 |
| BT + MRV + Degree | ✔ | 94 | 93 | 13 | 0 | 52.8 |
| BT + Forward Checking | ✔ | 548 | 987 | 907 | 6,896 | 13.2 |
| MRV + LCV + FC | ✔ | 149 | 165 | 85 | 1,186 | 7.2 |
| MRV + Degree + LCV + FC | ✔ | 127 | 138 | 58 | 976 | 9.5 |
| MRV + Degree + LCV + Propagim | ✔ | 81 | 80 | 0 | 640 | 15.3 |

**Mesatar** (27 kafaze, 3 numra fillestarë)

| Konfigurimi | Statusi | Nyje | Vendime | Backtracking | Eliminime | Koha (ms) |
|---|---|---|---|---|---|---|
| Backtracking bazik | ⏱ | 300,000 | 300,000 | 299,983 | 0 | 5,289.7 |
| BT + MRV | ⏱ | 30,396 | 30,396 | 30,357 | 0 | 20,000.2 |
| BT + MRV + Degree | ✔ | 3,205 | 3,204 | 3,126 | 0 | 2,315.5 |
| BT + Forward Checking | ✔ | 9,250 | 15,762 | 15,684 | 138,195 | 200.7 |
| MRV + LCV + FC | ✔ | 3,278 | 4,282 | 4,204 | 28,709 | 115.2 |
| MRV + Degree + LCV + FC | ✔ | 496 | 589 | 511 | 3,868 | 19.2 |
| MRV + Degree + LCV + Propagim | ✔ | 79 | 80 | 2 | 783 | 51.7 |

**I vështirë** (26 kafaze, pa numra fillestarë)

| Konfigurimi | Statusi | Nyje | Vendime | Backtracking | Eliminime | Koha (ms) |
|---|---|---|---|---|---|---|
| Backtracking bazik | ⏱ | 300,000 | 300,000 | 299,961 | 0 | 6,181.4 |
| BT + MRV | ⏱ | 22,665 | 22,665 | 22,637 | 0 | 20,000.5 |
| BT + MRV + Degree | ⏱ | 24,050 | 24,050 | 24,012 | 0 | 20,001.4 |
| BT + Forward Checking | ⏱ | 300,000 | 600,356 | 600,323 | 4,578,472 | 10,417.9 |
| MRV + LCV + FC | ✔ | 78,794 | 107,462 | 107,381 | 863,085 | 9,110.6 |
| MRV + Degree + LCV + FC | ⏱ | 105,670 | 140,614 | 140,573 | 1,132,851 | 20,000.2 |
| MRV + Degree + LCV + Propagim | ✔ | 104 | 118 | 37 | 2,025 | 1,001.0 |

**I pazgjidhshëm** (shembulli mesatar me shumat 27→28 dhe 13→12; totali mbetet 405)

| Konfigurimi | Statusi | Nyje | Vendime | Backtracking | Eliminime | Koha (ms) |
|---|---|---|---|---|---|---|
| Backtracking bazik | ⏱ | 294,294 | 294,294 | 294,281 | 0 | 20,000.1 |
| BT + MRV | ⏱ | 7,699 | 7,699 | 7,661 | 0 | 20,001.6 |
| BT + MRV + Degree | ⏱ | 7,436 | 7,436 | 7,406 | 0 | 20,000.1 |
| BT + Forward Checking | ∅ | 10,881 | 18,307 | 18,307 | 156,778 | 1,054.7 |
| MRV + LCV + FC | ∅ | 5,505 | 7,620 | 7,620 | 52,016 | 837.8 |
| MRV + Degree + LCV + FC | ∅ | 11,006 | 14,705 | 14,705 | 103,553 | 2,055.2 |
| MRV + Degree + LCV + Propagim | ∅ | 55 | 63 | 63 | 1,550 | 259.7 |

Krahasimi për shembullin "me numra fillestarë" gjendet në skript dhe në ndërfaqe. Atje të shtatë
konfigurimet përfundojnë, dhe backtracking-u bazik përdor 6 469 vendime kundrejt 64 të propagimit.

## 4. Analiza

1. **Bazik kundrejt MRV + LCV + FC.** Në shembullin e lehtë vendimet bien nga 122 118 në 165 (740× më pak)
   dhe koha nga 2.5 s në 7 ms. Në shembullin mesatar dhe në atë të vështirë, backtracking-u bazik nuk
   përfundon brenda buxhetit, ndërsa MRV + LCV + FC përfundon. Në të pazgjidhshmin, vetëm konfigurimet me
   inferencë arrijnë ta vërtetojnë mosekzistencën brenda 20 s.
2. **MRV pa inferencë** e ul shumë numrin e nyjeve, por çdo nyje kushton shumë, sepse vlerat e ligjshme të
   çdo qelize llogariten nga e para. Prandaj mbaron në kufirin kohor, jo në atë të nyjeve. Me FC, domenet
   janë gjithmonë gati dhe MRV kushton `O(n)` për nyje.
3. **Forward Checking** vetëm (me renditje statike) i redukton nyjet, por eliminon shumë vlera për nyje.
   Fuqia e tij shfaqet kur kombinohet me MRV: FC i mban domenet të sakta, dhe MRV i përdor ato.
4. **Degree heuristic** (si zgjidhës barazimesh) **nuk ndihmon gjithmonë.** Ndihmon shumë te "mesatari"
   (496 kundrejt 3 278 nyjeve), por e përkeqëson rezultatin te "i vështiri" (nuk përfundon) dhe pak edhe
   te "me numra fillestarë" (73 kundrejt 68). Këtu MRV prodhon shumë barazime, dhe kriteri i dytë ndikon
   fort në degën që provohet e para.
5. **Propagimi i plotë** (AC + GAC i kafazeve + hidden singles) është qartë më i miri. Kërkon 65–104 nyje
   në çdo puzzle të zgjidhshëm, 0–37 backtracking, dhe vërteton të pazgjidhshmin me 55 nyje. Kostoja për
   nyje është më e lartë (kërkimi i mbështetjes së kafazit), prandaj në puzzle-t e lehtë FC është pak më i
   shpejtë në kohë (7 ms kundrejt 15 ms). Në puzzle-t e vështirë, propagimi fiton me rende madhësie.
6. **Korrektësia:**
   - çdo zgjidhje verifikohet në mënyrë të pavarur (rreshta, kolona, kuti, shuma, përsëritje, numra fillestarë);
   - testet kontrollojnë që inferenca nuk heq kurrë vlerën e zgjidhjes së vërtetë;
   - të shtatë konfigurimet gjejnë të njëjtën zgjidhje unike;
   - asnjë konfigurim nuk raporton zgjidhje për instancat e pazgjidhshme.
