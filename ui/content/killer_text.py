"""Albanian explanatory texts for the Killer Sudoku page (Markdown + LaTeX)."""

PROBLEM = r"""
**Killer Sudoku** (shih p.sh. [sudoku.com/killer](https://sudoku.com/killer)) kombinon rregullat e
Sudoku-s me **kafaze**: grupe qelizash të lidhura, secili me një **shumë të kërkuar**.

* Çdo **rresht**, **kolonë** dhe **kuti 3×3** përmban shifrat 1–9 pa përsëritje.
* Shuma e shifrave në çdo **kafaz** është e barabartë me numrin në cepin e tij.
* Brenda një kafazi **shifrat nuk përsëriten**.
* Çdo qelizë i përket **vetëm një** kafazi.

Zakonisht nuk ka (ose ka shumë pak) numra fillestarë – informacioni vjen nga shumat.

**Burimi i shembujve.** Faqja e referencës nuk ofron konfigurime që mund të merren automatikisht.
Prandaj shembujt e zgjidhshëm janë **krijuar nga ky projekt** (gjenerator me *seed* të fiksuar) dhe
uniciteti i zgjidhjes së tyre është **verifikuar me kërkim të plotë CSP** – nuk janë puzzle zyrtare
të sudoku.com. Mund të futni edhe puzzle-in tuaj manualisht.
"""

FORMULATION = r"""
### Killer Sudoku si CSP $\;(X, D, C)$

**Variablat:** $X = \{X_{r,c} : r, c \in 1..9\}$ – 81 variabla, një për çdo qelizë.

**Domenet:** $D_{r,c} = \{1, \dots, 9\}$; për një numër fillestar $v$: $D_{r,c} = \{v\}$.

**Kufizimet:**

| Kufizimi | Formula | Numri |
|---|---|---|
| Rreshtat | $\text{AllDifferent}(X_{r,1}, \dots, X_{r,9})$ | 9 |
| Kolonat | $\text{AllDifferent}(X_{1,c}, \dots, X_{9,c})$ | 9 |
| Kutitë 3×3 | $\text{AllDifferent}(\text{kutia } b)$ | 9 |
| Shuma e kafazit $K$ | $\sum_{(r,c) \in K} X_{r,c} = s_K$ | 1 për kafaz |
| Pa përsëritje në kafaz | $\text{AllDifferent}(K)$ | 1 për kafaz me ≥ 2 qeliza |

Kafazet janë të ndara: $K_a \cap K_b = \emptyset$ (kontrollohet gjatë futjes).

**Forma binare.** Çdo AllDifferent mund të shkruhet si mosbarazime $X_i \ne X_j$: Sudoku standard ka
**810** çifte (çdo qelizë ka 20 "fqinjë"), plus çiftet brenda kafazeve që nuk janë tashmë fqinjë.
Kufizimi i shumës mbetet *n-ar* (përfshin të gjitha qelizat e kafazit).

**Grafi i kufizimeve:** dy qeliza janë fqinje nëse ndajnë një kufizim (rresht, kolonë, kuti ose kafaz) –
mbi këtë graf llogaritet *degree heuristic* dhe bëhet *forward checking*.

**Përfaqësimi:** domenet ruhen si maska bitësh (bit $v$ = vlera $v$ e lejuar); ndryshimet regjistrohen në
një *trail* dhe rikthehen në backtracking pa kopjuar gjendjen.

**Kriteri i përfundimit:** të gjitha 81 variablat kanë vlerë dhe asnjë kufizim nuk shkelet (zgjidhje),
ose kërkimi i plotë shteron të gjitha degët (vërtetim që nuk ka zgjidhje), ose arrihet kufiri i
nyjeve/kohës (pa përfundim).
"""

ALGORITHM = r"""
### Backtracking Search
```
BACKTRACK(assignment):
    if çdo variabël ka vlerë: return assignment
    X ← SELECT-VARIABLE()                    # statik / MRV / Degree / MRV+Degree
    for v in ORDER-VALUES(X):                # rritëse / LCV
        if inference = asnjë and v shkel një kufizim: continue
        cakto X = v
        if INFERENCE(X, v) nuk zbraz asnjë domen:      # asnjë / FC / propagim
            if BACKTRACK(): return zgjidhja
        anulo X = v dhe çdo eliminim (trail)  →  backtracking
    return dështim
```

| Teknika | Si funksionon | Çfarë përmirëson |
|---|---|---|
| **Backtracking bazik** | qelizat merren me radhë (rresht pas rreshti), vlerat 1→9; pranohet një vlerë nëse nuk ka përsëritje me fqinjët e caktuar dhe shuma e pjesshme e kafazit nuk e kalon $s_K$ (ose nuk është e barabartë kur kafazi plotësohet) | – (pika e krahasimit) |
| **MRV** (*Minimum Remaining Values*) | zgjidhet variabla me më pak vlera të ligjshme | *fail-first*: dështimet zbulohen afër rrënjës, pema tkurret shumë |
| **Degree heuristic** | ndër variablat me të njëjtin numër vlerash, zgjidhet ajo me më shumë kufizime me variabla të pacaktuara | zgjedhja ndikon sa më shumë variabla, zvogëlon faktorin e degëzimit më vonë |
| **LCV** (*Least Constraining Value*) | vlerat renditen sipas sa opsione u heqin fqinjëve të pacaktuar (më pak = më parë) | lë sa më shumë hapësirë për pjesën tjetër – gjen zgjidhjen më shpejt kur ekziston |
| **Forward Checking** | pas $X = v$: hiqet $v$ nga çdo fqinj i pacaktuar; qelizat e tjera të kafazit kufizohen në vlerat që përputhen me shumën e mbetur $R$: për $m$ qeliza të lira, $w \in [R - \max_{m-1},\; R - \min_{m-1}]$ ku $\min_k = \tfrac{k(k+1)}{2}$, $\max_k = \sum_{j=10-k}^{9} j$; domen bosh ⇒ dështim i menjëhershëm | dështimet zbulohen një hap para se të provohet variabla, jo pasi |
| **Propagim kufizimesh** (MAC) | pas çdo caktimi, deri në pikë fikse: (1) **AC për ≠**: kur një domen ka një vlerë, ajo hiqet nga fqinjët; (2) **GAC për kafazet**: mbahen vetëm vlerat që shfaqen në ndonjë kombinim të vlefshëm (shuma + pa përsëritje) – kërkim i *mbështetjes* mbi tuplet e kafazit; (3) **hidden singles**: nëse një shifër mund të shkojë vetëm në një qelizë të një njësie, qeliza merr atë vlerë | shumica e vendimeve dalin nga inferenca; kërkimi shpesh bëhet pothuajse linear |

Të gjitha rregullat e inferencës janë **korrekte** (heqin vetëm vlera që nuk shfaqen në asnjë zgjidhje),
prandaj kur kërkimi shteron, kjo **vërteton** që puzzle-i nuk ka zgjidhje. *Hidden singles* rrjedh nga
fakti që 9 qeliza të ndryshme me vlera 1–9 duhet t'i përmbajnë të 9 shifrat.

**Uniciteti:** me opsionin "kontrollo unicitetin" kërkimi vazhdon pas zgjidhjes së parë; nëse nuk gjen
një të dytë dhe kërkimi përfundon, zgjidhja është e vërtetuar unike.
"""

COMPLEXITY = r"""
### Kompleksiteti

**Hapësira e kërkimit:** $9^{81}$ caktime të mundshme; Sudoku i përgjithësuar $n^2 \times n^2$ është
**NP-i plotë**, ndaj nuk pritet algoritëm polinomial. Backtracking ka kohë $O(d^{\,n})$ në rastin më të keq
($d = 9$, $n$ = qeliza të lira).

**Kostoja për nyje:**

| Hapi | Kostoja |
|---|---|
| Kontroll konsistence (bazik) | $O(20 + |K|)$ |
| MRV / Degree | $O(n)$ me FC/propagim (domenet janë gati); $O(9 n \cdot 20)$ pa inferencë, sepse vlerat e ligjshme llogariten nga e para |
| LCV | $O(9 \cdot \text{fqinjë})$ |
| Forward Checking | $O(20 + |K|)$ |
| Propagim | AC: $O(e \cdot d)$ për çdo ndryshim; GAC i kafazit: deri në $O(d^{|K|})$ tuple (në praktikë i vogël falë krasitjes me shumë dhe kufij) |

**Hapësira (memoria):** $O(81)$ për domenet + *trail* me ndryshimet e degës aktuale ($O(81 \cdot d)$);
thellësia e rekursionit $\le 81$ – memoria është lineare, ndryshe nga A\*.

Inferenca më e fortë kushton më shumë për nyje, por zvogëlon numrin e nyjeve me rende madhësie –
krahasimi në tab-in *Krahasimi* e tregon me matje reale.
"""
