"""Albanian explanatory texts for the Blocked N-Queens page (Markdown + LaTeX)."""

PROBLEM = r"""
**Blocked N-Queens** (ASP Competition, KU Leuven –
[përkufizimi zyrtar](https://dtai.cs.kuleuven.be/events/ASP-competition/Benchmarks/BlockedQueens.shtml)):
jepet një tabelë $N \times N$ dhe $N$ mbretëresha. Disa qeliza janë **të bllokuara** dhe nuk mund
të mbajnë mbretëreshë. Dy mbretëresha janë në konflikt nëse ndajnë të njëjtin **rresht, kolonë
ose diagonale**. Zgjidhje është vendosja e të $N$ mbretëreshave në qeliza të pabllokuara pa asnjë konflikt.

* Qelizat e bllokuara **vetëm ndalojnë vendosjen**: ato nuk e ndërpresin vijën e sulmit
  (përkufizimi i konfliktit varet vetëm nga rreshti, kolona dhe diagonalja).
* Për disa konfigurime **nuk ekziston zgjidhje** (p.sh. $N=2$, $N=3$, ose kur bllokimet
  eliminojnë çdo zgjidhje). Në atë rast algoritmi duhet ta **vërtetojë** këtë.

**Formati hyrës (ASP):** `num(1). … num(N).` dhe `block(i,j).` për çdo qelizë të bllokuar
(rreshti $i$, kolona $j$, duke filluar nga 1). **Dalja:** `queen(i,j).` për çdo mbretëreshë.

*Shembulli zyrtar:* $N=4$, `block(1,1). block(2,2). block(4,3).` → një zgjidhje:
`queen(2,1). queen(4,2). queen(1,3). queen(3,4).`

**Qëllimi i modulit:** të zgjidhet problemi me **A\***, të krahasohen disa heuristika dhe të
propozohet një heuristikë *admissible* e argumentuar matematikisht.
"""

FORMULATION = r"""
### Hapësira e gjendjeve (formulim inkremental, rresht pas rreshti)

| Elementi | Përkufizimi |
|---|---|
| **Gjendja** $n$ | vendosje pa konflikte e $k$ mbretëreshave në rreshtat $0,\dots,k-1$: $n = (c_0, \dots, c_{k-1})$ |
| **Gjendja fillestare** | tabela bosh, $k = 0$ |
| **Veprimet** $A(n)$ | vendos mbretëreshë në rreshtin $k$, kolonën $c$, ku $(k,c)$ nuk është e bllokuar dhe nuk sulmohet nga asnjë mbretëreshë e vendosur |
| **Gjendja pasuese** | $(c_0,\dots,c_{k-1}) \to (c_0,\dots,c_{k-1}, c)$ |
| **Testi i qëllimit** | $k = N$ (mungesa e konflikteve është invariant i ruajtur nga veprimet) |
| **Kostoja** | çdo veprim kushton $1$ |

Kufizimet: $\;c_i \ne c_j,\;\; |c_i - c_j| \ne |i - j|\;\; (i \ne j),\;\; (i, c_i) \notin B$,
ku $B$ është bashkësia e qelizave të bllokuara. Kufizimi i rreshtit plotësohet nga vetë formulimi.

### Funksioni i vlerësimit të A\*

$$f(n) = g(n) + h(n)$$

* $g(n) = k$ — kostoja e rrugës nga fillimi: numri i mbretëreshave të vendosura.
* $h(n)$ — vlerësimi i kostos së mbetur deri te një zgjidhje.
* $f(n)$ — vlerësimi i kostos totale të zgjidhjes më të lirë që kalon nëpër $n$.

**Kostoja e saktë e mbetur:**
$$h^*(n) = \begin{cases} N - k & \text{nëse } n \text{ mund të plotësohet në zgjidhje} \\ \infty & \text{nëse } n \text{ është rrugë qorre} \end{cases}$$

Meqë çdo zgjidhje ka saktësisht koston $N$, **çdo zgjidhje e gjetur është me kosto minimale**.
Prandaj vlera praktike e heuristikës këtu nuk është gjetja e zgjidhjes më të lirë, por
**reduktimi i numrit të nyjeve të zgjeruara** – kryesisht duke njohur herët rrugët qorre.

### Përfaqësimi efikas
* Gjendja ruan tuple-in e kolonave dhe tri **bitmaska**: kolonat e zëna, diagonalet "/" ($r+c$)
  dhe diagonalet "\\" ($c-r+N-1$). Qelizat e lira të një rreshti llogariten me operacione bitesh në $O(1)$.
* **Priority queue** me `heapq`, renditje sipas $(f,\, -g,\, \text{radha e futjes})$: barazimet
  zgjidhen në favor të nyjes më të thellë, pastaj FIFO – i njëjti rregull për të gjitha heuristikat.
* Meqë rreshtat mbushen me radhë fikse, çdo gjendje arrihet nga **një rrugë e vetme** (graf = pemë),
  pra nuk lindin gjendje të përsëritura. Për siguri ruhet edhe një bashkësi *closed*.
"""

ALGORITHM = r"""
### A\* Search
```
frontier ← {start},  closed ← ∅
while frontier ≠ ∅:
    n ← nyja me f më të vogël            # heapq.heappop
    if n ∈ closed: continue
    closed ← closed ∪ {n}
    if goal(n): return n                  # testi në momentin e zgjerimit
    for çdo veprim (k, c) i lejuar:
        n' ← place(n, c);  h' ← h(n')
        if h' = ∞: krasit n'              # rrugë qorre e vërtetuar
        else: push(n', f = g(n)+1+h')
return "nuk ka zgjidhje"                  # pema u shterua
```
Nëse frontier-i zbrazet, instanca **vërtetohet pa zgjidhje**: pema është e fundme dhe u hodhën
vetëm degë me $h=\infty$, që secila heuristikë e kthen *vetëm* kur ka provë që dega është qorre.

### Heuristikat
Shënojmë $R = \{k,\dots,N-1\}$ rreshtat bosh dhe $a_r$ numrin e qelizave të lira
(të pabllokuara dhe të pasulmuara) në rreshtin $r \in R$.

---
**H1 – Mbretëreshat e mbetura** $\quad h_1(n) = N - k$

*Intuita:* duhen edhe $N-k$ veprime. *Admissible:* në gjendje të plotësueshme $h_1 = N-k = h^*$;
në rrugë qorre $h^* = \infty \ge h_1$. *Consistent:* për çdo kalim $n \to n'$ me kosto 1,
$h_1(n) = N-k = 1 + (N-k-1) = c(n,n') + h_1(n')$. *Dobësia:* $f \equiv N$ për çdo nyje – nuk dallon
asgjë, A\* udhëhiqet vetëm nga rregulli i barazimit (sillet si kërkim në thellësi) dhe nuk njeh
kurrë rrugë qorre.

---
**H2 – Qelizat e padisponueshme** $\quad h_2(n) = \sum_{r \in R} (N - a_r)$

*Intuita (least-constraining value):* preferohen vendosjet që shkatërrojnë sa më pak opsione në
rreshtat e ardhshëm. *Jo admissible – kundërshembull:* $N=4$ pa bllokime, mbretëresha në rreshtin 1,
kolonën 2. Gjendja plotësohet në zgjidhjen $(2,4,1,3)$, pra $h^*=3$; por rreshtat 2–4 kanë
$3+2+1 = 6$ qeliza të padisponueshme, $h_2 = 6 > 3$. *Jo consistent:* çdo heuristikë consistent me
$h(\text{qëllim})=0$ është admissible; meqë $h_2$ nuk është admissible, nuk është as consistent.

---
**H3 – Rreshti më i kufizuar** $\quad h_3(n) = (N-k) + \left(N - \min_{r \in R} a_r\right)$, dhe $\infty$ nëse $\min a_r = 0$

*Intuita (fail-first / MRV):* një gjendje ku rreshti më i ngushtë ka pak opsione është e rrezikshme;
nëse një rresht nuk ka asnjë opsion, gjendja është qorre (kjo pjesë është e saktë: $h^* = \infty$).
*Jo admissible – kundërshembull:* e njëjta gjendje si më lart: rreshti 2 ka vetëm 1 qelizë të lirë,
$h_3 = 3 + (4-1) = 6 > 3 = h^*$. *Jo consistent* (po ai argument si te H2).

---
**H4 – Relaksimi me përputhje (heuristika e propozuar)**
$$h_4(n) = \begin{cases} N-k & \text{nëse grafi bipartit } R \times \text{kolona, me brinjë } (r,c) \text{ për qelizat e lira, ka përputhje të plotë} \\ \infty & \text{përndryshe} \end{cases}$$

*Ideja:* relaksohet problemi duke hequr **vetëm kufizimet diagonale ndërmjet mbretëreshave të
ardhshme** (ruhen bllokimet dhe sulmet nga mbretëreshat e vendosura). Mbretëreshat e mbetura duhet
të zënë rreshta dhe kolona të ndryshme në qeliza të lira – pra një përputhje e plotë rresht→kolonë.
Ekzistenca kontrollohet me algoritmin e Kuhn-it (rrugë shtuese).

*Teorema (admissibility).* $h_4(n) \le h^*(n)$ për çdo $n$.
*Vërtetim.* (i) Nëse $n$ plotësohet në zgjidhje, ajo zgjidhje vendos një mbretëreshë në çdo rresht
$r \in R$, në kolona të ndryshme, në qeliza të pabllokuara dhe të pasulmuara nga mbretëreshat e
vendosura – kjo është vetë një përputhje e plotë. Pra $h_4(n) = N-k = h^*(n)$. (ii) Nëse $n$ është
qorre, $h^*(n) = \infty \ge h_4(n)$. Kështu $h_4$ **nuk e mbivlerëson kurrë** koston e mbetur, dhe
kthen $\infty$ vetëm kur relaksimi – rrjedhimisht edhe problemi origjinal – nuk ka zgjidhje. $\blacksquare$

*Teorema (consistency).* Për kalimin $n \to n'$ (vendosja e $(k,c)$): nëse $h_4(n') = \infty$,
mosbarazimi $h_4(n) \le 1 + h_4(n')$ vlen trivialisht. Përndryshe ekziston përputhje e plotë $M'$
për $n'$; qelizat e lira në $n'$ janë nënbashkësi e atyre në $n$, dhe kolona $c$ nuk përdoret nga
$M'$, prandaj $M' \cup \{(k,c)\}$ është përputhje e plotë për $n$: $h_4(n) = N-k = 1 + h_4(n')$. $\blacksquare$

*Dominimi:* $h_4(n) \ge h_1(n)$ kudo (barazi kur është e fundme), por $h_4$ zbulon rrugët qorre që
$h_1$ nuk i sheh. Ajo përgjithëson edhe testin "rresht pa qeliza" të H3 (kusht i Hall-it për një
rresht) dhe kap rastet si "kolonë e bllokuar", që H3 nuk i kap.

**Pse kjo heuristikë?** Analiza tregoi se (1) H1 është admissible por e paditur; (2) H2 dhe H3
japin informacion, por e mbivlerësojnë $h^*$ dhe, sidomos H3, e shtyjnë A\* drejt nyjeve të cekëta
(më shumë zgjerime në tabela të mëdha); (3) e vetmja mënyrë që një heuristikë admissible të jetë
informative këtu është njohja e rrugëve qorre, sepse $h^* \in \{N-k, \infty\}$. H4 e bën këtë me
një relaksim të vërtetuar. Shih tab-in **Analiza e admissibility** për verifikimin empirik kundrejt $h^*$.
"""

COMPLEXITY = r"""
### Kompleksiteti

**Madhësia e hapësirës.** Në nivelin $k$ ka më së shumti $N!/(N-k)!$ vendosje me kolona të
ndryshme, pra numri i gjendjeve është $O(N!)$ (në praktikë shumë më pak, p.sh. 2 057 gjendje
të arritshme për $8\times 8$ bosh). Faktori i degëzimit $b \le N$, thellësia $d = N$.

**Koha.** Në rastin më të keq A\* zgjeron të gjitha gjendjet: $O(b^d)$, i kufizuar nga $O(N!)$.
Kostoja për një zgjerim: deri në $N$ pasardhës; për secilin vlerësohet $h$:

| Heuristika | Kostoja e $h$ për një nyje |
|---|---|
| H1 | $O(1)$ |
| H2, H3 | $O(N)$ (një maskë bitesh për çdo rresht bosh) |
| H4 | $O(N) + O(N \cdot E)$ për përputhjen e Kuhn-it, $E \le N^2$ → $O(N^3)$ |

Operacionet e heap-it kushtojnë $O(\log |F|)$, ku $|F|$ është madhësia e frontier-it.

**Hapësira.** A\* ruan frontier-in dhe bashkësinë *closed*: $O(b^d)$ në rastin më të keq –
kufizimi kryesor praktik i A\*. Çdo gjendje zë $O(N)$ (tuple) + 3 numra të plotë (bitmaska).

**Garancitë.** A\* është *i plotë* në këtë pemë të fundme (krasitja bëhet vetëm në rrugë qorre të
vërtetuara). Me heuristikë admissible/consistent (H1, H4), nyjet zgjerohen me $f$ jo-zbritëse dhe
zgjidhja e parë është optimale; këtu kjo vlen për çdo heuristikë sepse të gjitha zgjidhjet kanë koston $N$.
"""

HEURISTIC_TABLE = r"""
| | Formula | Admissible | Consistent | Zbulon rrugë qorre |
|---|---|---|---|---|
| **H1** | $N-k$ | ✅ (vërtetim) | ✅ | ❌ |
| **H2** | $\sum_{r}(N-a_r)$ | ❌ (kundërshembull) | ❌ | ❌ |
| **H3** | $(N-k)+(N-\min_r a_r)$ | ❌ (kundërshembull) | ❌ | vetëm rresht bosh |
| **H4** | $N-k$ ose $\infty$ (përputhje) | ✅ (vërtetim) | ✅ | rresht/kolonë/kushti i Hall-it |
"""
