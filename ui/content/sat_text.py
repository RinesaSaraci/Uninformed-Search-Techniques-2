"""Albanian explanatory texts for the SAT party-seating page (Markdown + LaTeX)."""

PROBLEM = r"""
Në një aheng janë ftuar **100 mysafirë** që duhet të ulen në **10 tavolina** me nga **10 karrige**.
Duhet të plotësohen njëkohësisht pesë kufizime:

1. Çdo mysafir ulet në **saktësisht një** tavolinë.
2. Çdo tavolinë ka **saktësisht 10** mysafirë.
3. Çiftet **e papajtueshme** nuk ulen në të njëjtën tavolinë.
4. Çiftet **"bashkë"** ulen patjetër në të njëjtën tavolinë.
5. Në çdo tavolinë $|\#\text{meshkuj} - \#\text{femra}| \le 3$.

Ky është një **problem kënaqshmërie** (jo optimizimi): kërkohet *çdo* vendosje e vlefshme, ose
vërtetimi që nuk ekziston asnjë. Problemi kodohet si formulë e logjikës propozicionale në
**CNF** dhe zgjidhet me një **SAT solver CDCL** (PySAT: Glucose, MiniSat, CaDiCaL, …).

Përgjigjja **SAT** shoqërohet me vendosjen e dekoduar nga modeli; përgjigjja **UNSAT** është vërtetim
që asnjë vendosje nuk ekziston – në atë rast nuk shfaqet asnjë vendosje.
"""

FORMULATION = r"""
### Variablat
$$x_{i,t} = 1 \iff \text{mysafiri } i \text{ ulet në tavolinën } t, \qquad i \in \{1..G\},\; t \in \{1..T\}$$
Për instancën standarde: $G \cdot T = 100 \cdot 10 = 1000$ variabla kryesore.

### Kufizimet dhe shndërrimi në CNF

**(1a) Të paktën një tavolinë** – një klauzolë për mysafir:
$\displaystyle \bigvee_{t=1}^{T} x_{i,t}$

**(1b) Jo më shumë se një tavolinë** – kodim *pairwise* (çift pas çifti):
$\neg x_{i,t} \lor \neg x_{i,u}$ për çdo $t < u$. Me $T = 10$ kjo jep $\binom{10}{2} = 45$
klauzola për mysafir, pa variabla ndihmëse – për $T$ të vogël është kodimi më i thjeshtë dhe i fortë.

**(2) Kapaciteti** – kufizim kardinaliteti $\displaystyle \sum_{i=1}^{G} x_{i,t} = C$ për çdo tavolinë,
i shndërruar në CNF me **sequential counter** (shih më poshtë).

**(3) Çift i papajtueshëm** $(a,b)$: $\;\neg x_{a,t} \lor \neg x_{b,t}\;$ për çdo $t$ – "jo të dy në $t$".

**(4) Çift "bashkë"** $(a,b)$: $\;x_{a,t} \leftrightarrow x_{b,t}$, d.m.th.
$(\neg x_{a,t} \lor x_{b,t}) \land (x_{a,t} \lor \neg x_{b,t})$ për çdo $t$. Bashkë me (1) kjo do të
thotë "në të njëjtën tavolinë".

**(5) Balanca gjinore** – pseudo-Boolean: $\displaystyle \Big|\sum_{i \in M} x_{i,t} - \sum_{i \in F} x_{i,t}\Big| \le D$, me $D = 3$.

Dy shndërrime **ekuivalente**, të dyja të implementuara:

* **Forma PB e përgjithshme.** Me $x = 1 - \neg x$:
  $\sum_M x - \sum_F x \le D \iff \sum_M x + \sum_F \neg x \le D + |F|$, dhe ngjashëm për $\ge -D$. Pra
  $$|F| - D \;\le\; \sum_{i\in M} x_{i,t} + \sum_{i \in F} \neg x_{i,t} \;\le\; |F| + D$$
  – një kufizim kardinaliteti mbi literale (disa të mohuara). Nuk varet nga kufizimi (2).
* **Forma me kufij (e paracaktuar, më e vogël).** Çdo model i (2) ka $m + f = C$ në çdo tavolinë, prandaj
  $|m - (C - m)| \le D \iff \lceil (C-D)/2 \rceil \le m \le \lfloor (C+D)/2 \rfloor$.
  Për $C = 10, D = 3$: $\;4 \le \sum_{i \in M} x_{i,t} \le 6$ – kardinalitet vetëm mbi meshkujt.
  Ekuivalenca vlen për çdo vendosje që plotëson (2), d.m.th. për çdo model të formulës.

**Pse forma me kufij është e paracaktuar – matje reale** (Glucose 4.2, sequential counter ynë):

| Instanca | Klauzola: kufij / PB | Koha e zgjidhjes: kufij / PB |
|---|---|---|
| 50 M / 50 F, pa çifte (SAT) | 57 920 / 202 550 | 0.01 s / 0.69 s |
| 60 M / 40 F, i ngushtë (SAT) | 61 220 / 182 650 | 0.02 s / 6.98 s |
| 7 meshkuj bashkë (UNSAT) | 58 040 / 202 670 | 0.00 s / 15.26 s |

Forma PB numëron mbi të 100 literalet me kufij rreth $|F| \pm D \approx 50$, pra numërues shumë më i
madh; forma me kufij numëron vetëm meshkujt deri në $U + 1 = 7$. Të dyja janë të sakta (testet i
krahasojnë me *brute force*), por modelimi i mirë e bën problemin qindra herë më të lehtë.

### Sequential counter (enkodimi i kardinalitetit)
Për $\;lo \le \sum_{i=1}^{n} \ell_i \le hi\;$ krijohen regjistra $R_{i,j}$ = "të paktën $j$ nga $\ell_1..\ell_i$ janë të vërtetë":

| Klauzola | Kuptimi |
|---|---|
| $\neg R_{i-1,j} \lor R_{i,j}$ | numri nuk zvogëlohet |
| $\neg \ell_i \lor \neg R_{i-1,j-1} \lor R_{i,j}$ | $\ell_i$ e rrit numrin me 1 |
| $\neg R_{i,j} \lor R_{i-1,j} \lor \ell_i$ | numri rritet vetëm nga $\ell_i$ … |
| $\neg R_{i,j} \lor R_{i-1,j} \lor R_{i-1,j-1}$ | … dhe vetëm me 1 |
| $\neg R_{n,hi+1}$ dhe $R_{n,lo}$ | kufiri i sipërm dhe i poshtëm |

Me induksion: në çdo model $R_{i,j} \iff \sum_{k \le i} \ell_k \ge j$. Dy rreshtat e parë ("lart")
mjaftojnë për kufirin $\le hi$, dy të fundit ("poshtë") për kufirin $\ge lo$. Madhësia: $O(n \cdot K)$
variabla me $K = \max(lo, hi+1)$.

**Pse sequential counter?**
* Kodimi naiv i "$\le 10$ nga 100" kërkon $\binom{100}{11} \approx 1.4 \cdot 10^{14}$ klauzola – i pamundur.
  Sequential counter kërkon $\approx 4 \cdot 100 \cdot 11$ klauzola për tavolinë.
* $K$ këtu është i vogël ($C = 10$, meshkuj $\le 6$), pra $O(nK)$ është kompakt.
* *Unit propagation* mbi të e ruan konsistencën (Sinz, 2005): sapo 10 mysafirë ulen në një tavolinë,
  të gjithë të tjerët përjashtohen automatikisht.
* **Një numërues i vetëm shërben për të dy kufijtë** (≤ dhe ≥). Për "saktësisht 10 nga 100" kjo jep
  1 045 variabla ndihmëse kundrejt 1 800 të sequential counter-it të PySAT (dy numërues të veçantë),
  me çmimin e pak më shumë klauzolave (4 071 kundrejt 3 600), sepse kodohen të dy drejtimet e
  ekuivalencës. Kur ka vetëm një kufi, shtohet vetëm drejtimi i nevojshëm (≈ $2nK$ klauzola, si te Sinz).
* Është i thjeshtë për t'u verifikuar – testet e krahasojnë me *brute force*. Për krahasim mund të
  zgjidhen edhe **Totalizer**, **Sorting/Cardinality networks** etj. nga PySAT.
"""

ALGORITHM = r"""
### Rrjedha e zgjidhjes
1. **Modeli** – mysafirët, gjinia, tavolinat, çiftet.
2. **Enkodimi** – çdo kufizim → një *grup klauzolash* me emër (shih tab-in "CNF").
3. **Solver-i CDCL** – *Conflict-Driven Clause Learning*: vendime + *unit propagation*; në konflikt
   analizohet shkaku, mësohet një klauzolë e re dhe bëhet *backjump* jo-kronologjik; heuristika VSIDS,
   *restarts*. Solver-i është i plotë: përgjigjet SAT (me model) ose UNSAT (me vërtetim).
4. **Dekodimi** – për çdo mysafir merret tavolina $t$ me $x_{i,t} = 1$.
5. **Verifikimi i pavarur** – të 5 kufizimet kontrollohen drejtpërdrejt mbi vendosjen, pa përdorur CNF-në.

### Shpjegimi i UNSAT (unsat core)
Çdo grup klauzolash $g$ merr një variabël selektor $s_g$; klauzolat shtohen si $(c \lor \neg s_g)$ dhe
solver-i thirret me supozimet $\{s_g = 1\}$. Në rast UNSAT, solver-i kthen një **core** – një nënbashkësi
supozimesh që janë kontradiktore së bashku. Me minimizim *deletion-based* (heq një nga një dhe
kontrollon nëse mbetet UNSAT) fitohet një shpjegim i vogël, p.sh. "#1 bashkë me #2, #2 bashkë me #3,
#1 i papajtueshëm me #3".

### Kufizim i njohur: argumentet e numërimit
Disa instanca UNSAT kanë një shkak **aritmetik** (p.sh. 99 mysafirë për 100 vende, ose 70 meshkuj kur
lejohen maksimumi $10 \cdot 6 = 60$). Këto janë variante të **parimit të kafazit të pëllumbave**
(*pigeonhole principle*), për të cilin çdo vërtetim me rezolucion – pra edhe çdo solver CDCL – ka
gjatësi eksponenciale (Haken, 1985). Solver-i mund të mos përfundojë brenda kufirit kohor; atëherë
aplikacioni raporton "kufiri u arrit" dhe **nuk** pretendon UNSAT nga solver-i. Analiza paraprake e
jep veçmas vërtetimin aritmetik (kusht i nevojshëm, jo metoda e zgjidhjes).
"""

COMPLEXITY = r"""
### Kompleksiteti

**SAT është NP-i plotë** (Cook–Levin). Solver-at CDCL janë eksponencialë në rastin më të keq, por në
praktikë zgjidhin instanca me qindra mijëra klauzola në milisekonda.

**Madhësia e formulës** (forma me kufij, kodimi ynë):

| Kufizimi | Klauzola | Variabla ndihmëse |
|---|---|---|
| (1) një tavolinë | $G\,(1 + \binom{T}{2})$ = 4 600 | 0 |
| (2) kapaciteti | $\approx 4 \cdot G \cdot (C+1) \cdot T$ | $\approx G (C+1) T$ |
| (3) të papajtueshëm | $|I| \cdot T$ | 0 |
| (4) bashkë | $2\,|B| \cdot T$ | 0 |
| (5) gjinia | $\approx 4 \cdot |M| \cdot (U+1) \cdot T$ | $\approx |M|(U+1)T$ |

Gjithsej $O(G T^2 + G C T + (|I| + |B|) T)$ – lineare në numrin e mysafirëve dhe çifteve. Për instancën
standarde: ≈ 14 700 variabla dhe ≈ 58 000 klauzola (numrat e saktë shfaqen pas ekzekutimit).

**Hapësira:** solver-i ruan formulën dhe klauzolat e mësuara; memorja rritet me numrin e konflikteve.

**Kostoja e verifikimit:** $O(G + |I| + |B| + T)$ – lineare.
"""
