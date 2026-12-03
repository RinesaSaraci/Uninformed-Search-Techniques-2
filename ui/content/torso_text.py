"""Albanian explanatory texts for the Torso Decompositions page (Markdown + LaTeX)."""

PROBLEM = r"""
**SpOC-3, Challenge 1: Torso Decompositions** – sfidë e *Space Optimisation Competition* të ESA
Advanced Concepts Team, GECCO 2024
([faqja zyrtare](https://optimise.esa.int/challenge/spoc-3-torso-decompositions/About),
[repo zyrtar](https://github.com/esa/SpOC3)). Përkufizimi më poshtë është nxjerrë nga README zyrtare
dhe nga kodi zyrtar i vlerësimit (`graph_torso_udp`), jo i supozuar.

**Inputi:** një graf i lidhur, i padrejtuar $G$ me nyje $V = \{0, \dots, n-1\}$, dhënë si listë brinjësh
(`u v` në çdo rresht, skedar `.gr`). Instancat zyrtare: `easy` (n = 1357), `medium` (n = 1399),
`hard` (n = 2426).

**Zgjidhja (vektori i vendimit):** $x = [p_1, \dots, p_n, t]$ – një **permutacion** i nyjeve dhe një
**prag** $t \in \{0, \dots, n-1\}$.

**Eliminimi:** permutacioni orienton brinjët ($u \to v$ nëse $u$ vjen para $v$). Duke skanuar nga e
majta në të djathtë, për çdo nyje $u$ me dy fqinjë dalës $v, w$ që nuk janë të lidhur, shtohet brinja
$\{v, w\}$ (*fill edge*). **Torso** janë $n - t$ nyjet e fundit (madhësia $n - t$); **gjerësia** e
torso-s është shkalla dalëse maksimale e një nyjeje të torso-s (duke llogaritur brinjët e reja).

**Dy objektiva:** (1) torso sa më e madhe, pra $t$ sa më i vogël; (2) gjerësia sa më e vogël.
Ato janë në konflikt: një torso më e madhe zakonisht ka gjerësi më të madhe.

**Vlerësimi zyrtar:** dorëzohen deri në **20 vektorë**; cilësia matet me **hypervolume** të pikave
$(\text{gjerësia}, t)$ me pikë reference $(n, n)$; score-i në leaderboard është $-HV$ (më i vogël = më mirë).
Nëse ndonjë nyje (kudo në permutacion) ka shkallë > 500, gjerësia vlerësohet si **501**.

Shembulli i README-së: grafi me 10 nyje dhe $x = [0,1,2,4,5,3,6,8,9,7,6]$ jep torso me madhësi 4 dhe
gjerësi 2 – ky aplikacion e riprodhon saktësisht (shih instancën "Shembulli i README-së").
"""

FORMULATION = r"""
### Formulimi matematik
Për permutacionin $\pi$, le të jetë $d_i(\pi)$ shkalla e nyjes $\pi_i$ në momentin e eliminimit (fqinjët
e mbetur, përfshirë brinjët e mbushjes). Atëherë
$$\text{width}(\pi, t) = \begin{cases}\max_{i \ge t} d_i(\pi) & \text{nëse } \max_i d_i(\pi) \le 500\\ 501 & \text{përndryshe}\end{cases}
\qquad f(x) = \big(\text{width}(\pi, t),\; t\big) \to \min$$

**Kufizimet:** $\pi$ është permutacion i $\{0..n-1\}$ (pa përsëritje), $t \in \{0..n-1\}$, gjatësia $n+1$,
maksimumi 20 vektorë. Çdo vektor i shfaqur kontrollohet me këto rregulla para se të quhet i vlefshëm.

### Vëzhgimi kyç (i nxjerrë nga përkufizimi)
Një eliminim i vetëm jep $d_i$ për **çdo** pozicion, pra gjerësinë për **çdo** prag njëherësh:
$$W_\pi(t) = \max_{i \ge t} d_i(\pi) \quad (\text{shkallë jo-rritëse në } t).$$
Pikat jo-të-dominuara $\{(W_\pi(t), t)\}$ formojnë "shkallët" (*staircase*) e $\pi$. Prandaj kërkimi bëhet
mbi permutacione; pragu zgjidhet optimalisht më pas.

### Funksioni objektiv për metaheuristikat
$$F(\pi) = \frac{HV^*(\pi)}{n^2}, \qquad HV^*(\pi) = \max_{S \subseteq \text{staircase}(\pi),\, |S| \le 20} HV(S; (n,n))$$
– pikërisht score-i zyrtar i dorëzimit më të mirë që përdor vetëm $\pi$. Nënbashkësia optimale me ≤ 20 pika
gjendet **saktësisht** me programim dinamik $O(20\,m^2)$ (m = pikat e shkallëve).

**Tie-break leksikografik** (opsional, i paracaktuar): në pllajat e $F$ zbritet
$S(\pi) = \sum_i d_i^2$ (masë e mbushjes) e shkallëzuar që të jetë $< 1/n^2$ – më e vogël se hapi më i vogël
i HV-së (HV merr vlera të plota). Kështu nuk e ndryshon kurrë renditjen sipas HV-së, vetëm e udhëheq
kërkimin nëpër barazime. Rezultatet raportohen gjithmonë vetëm me HV-në zyrtare.

**Arkivi:** pikat e shkallëve të çdo permutacioni të vlerësuar ruhen në një arkiv jo-të-dominuar (secila
me permutacionin e vet). Dorëzimi final = nënbashkësia optimale ≤ 20 e arkivit – mund të kombinojë
permutacione të ndryshme, siç e lejon formati zyrtar.

### Elementet e kërkimit
* **Hapësira e zgjidhjeve:** $n!$ permutacione (pragu llogaritet).
* **Zgjidhja fillestare:** *min-degree* (eliminohet gjithmonë nyja me shkallën aktuale më të vogël –
  heuristikë klasike për treewidth), *min-degree me barazime të rastit*, ose permutacion i rastit
  (si `udp.example()` zyrtar; te medium/hard pothuajse gjithmonë kalon 500).
* **Operatorët e fqinjësisë:** `swap` (ndërron dy pozicione), `insert` (zhvendos një nyje),
  `reverse` (kthen një segment ≤ L), `guided` (zgjedh pozicionin me probabilitet $\propto (d_i+1)^2$ –
  nyjet "pengesë" që përcaktojnë gjerësinë – dhe e rivendos nyjen diku tjetër).
* **Kriteri i përfundimit:** buxheti i vlerësimeve (i njëjtë për të gjitha algoritmet, për krahasim
  të drejtë) ose kufiri kohor.
"""

ALGORITHM = r"""
| Algoritmi | Parimi | Parametrat | Gjenerimi i fqinjëve | Si shmanget optimumi lokal | Ndalimi |
|---|---|---|---|---|---|
| **Hill Climbing** (stokastik) | pranon një fqinj të rastit vetëm nëse $F$ nuk përkeqësohet | lëvizje të barabarta (po/jo), durimi, forca e rinisjes | 1 fqinj i rastit për iteracion | lëvizje anash në pllaja; **rinisje** nga zgjidhja më e mirë e çrregulluar me $k$ lëvizje pas *durimit* iteracionesh pa përmirësim | buxheti |
| **Simulated Annealing** | pranon përkeqësime me probabilitet $e^{\Delta/T}$ (Metropolis) | $p_0$ (pranimi fillestar), raporti përfundimtar $T_f/T_0$, mostrat e kalibrimit | 1 fqinj i rastit | temperatura e lartë në fillim lejon dalje nga optimumet; $T_0 = -\bar\Delta^- / \ln p_0$ nga mostra lëvizjesh që përkeqësojnë; ftohje gjeometrike $T \leftarrow \alpha T$ me $\alpha$ që arrin $T_f$ në fund të buxhetit | buxheti |
| **Tabu Search** | lëviz te fqinji më i mirë jo-tabu, edhe nëse është më i keq | numri i kandidatëve $K$, *tenure* | $K$ fqinjë të rastit për iteracion, vlerësohen të gjithë | nyjet e lëvizura janë tabu për *tenure* iteracione (pengon kthimin pas); **aspiratë**: lejohet një lëvizje tabu nëse jep rekord të ri | buxheti |
| **Genetic Algorithm** | popullatë permutacionesh që evoluon | madhësia e popullatës, elita, turneu, $p_c$, $p_m$ | **OX** (*order crossover*): ruan një segment të prindit 1 dhe plotëson renditjen e prindit 2; mutacion me 1–3 lëvizje fqinjësie | diversiteti i popullatës (fillim nga min-degree me barazime të rastit + çrregullime), kryqëzimi kombinon rajone të ndryshme | buxheti |

Të katër algoritmet përdorin **të njëjtin vlerësues, të njëjtin arkiv dhe të njëjtët operatorë**, kështu
që dallimet vijnë nga strategjia e kërkimit. Asnjëra metodë nuk vërteton optimalitetin – rezultatet janë
zgjidhje të vlefshme, të krahasuara eksperimentalisht.
"""

COMPLEXITY = r"""
### Kompleksiteti

**Vlerësimi i një permutacioni** (loja e eliminimit me bitset): për nyjen $v$ me shkallë $d_v$ bëhen
$d_v$ operacione OR/AND mbi numra me $n$ bite, pra $O\big(\sum_v d_v \cdot n/64\big)$ fjalë makine,
$\le O(n \cdot w \cdot n/64)$ ku $w$ është gjerësia. Matje: easy ≈ 3 ms, medium ≈ 30 ms, hard ≈ 150 ms
(min-degree); permutacionet që kalojnë 500 ndërpriten herët.

**Hypervolume:** $O(m \log m)$; **nënbashkësia optimale ≤ 20:** $O(20\, m^2)$ me numpy ($m$ = pika në shkallë,
$m \le w + 1$).

**Për iteracion:** HC dhe SA – 1 vlerësim; Tabu – $K$ vlerësime; GA – (popullata − elita) vlerësime për
gjeneratë. Krahasimi bëhet me të njëjtin numër vlerësimesh.

**Memoria:** $O(n^2/8)$ bajt për bitset-et e grafit gjatë eliminimit (≈ 0.7 MB për hard), $O(n)$ për
permutacion; GA ruan $P$ permutacione; arkivi ≤ $n$ pika.

**Kufizimet:** problemi i gjetjes së një renditjeje eliminimi me gjerësi minimale është NP-i vështirë
(treewidth), ndaj metaheuristikat japin zgjidhje të mira por pa garanci optimaliteti.
"""
