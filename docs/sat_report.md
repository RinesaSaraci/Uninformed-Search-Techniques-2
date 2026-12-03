# Moduli 2 – Party Seating si SAT: formulimi dhe rezultatet

Shifrat u prodhuan me `python scripts/sat_benchmark.py`. Mjedisi: Python 3.14, PySAT 1.9.dev25,
solver Glucose 4.2, kufi kohor 20 s, Windows 11. Numri i variablave dhe klauzolave është determinist.
Kohët dhe konfliktet janë nga **një ekzekutim i vetëm**. Koha e një solver-i CDCL ndryshon shumë nga
një instancë te tjetra, prandaj krahasimi i enkodimeve është tregues, jo statistikisht i fortë.

## 1. Formulimi

Variablat: `x(i,t) = 1` ⇔ mysafiri `i` ulet në tavolinën `t`. Për 100 × 10 kjo jep 1 000 variabla.

| Kufizimi | Formula | CNF |
|---|---|---|
| (1a) të paktën një tavolinë | `⋁_t x(i,t)` | 1 klauzolë për mysafir |
| (1b) jo më shumë se një | `¬x(i,t) ∨ ¬x(i,u)`, t < u | pairwise: 45 klauzola për mysafir, pa variabla ndihmëse |
| (2) kapaciteti | `Σ_i x(i,t) = 10` | sequential counter |
| (3) i papajtueshëm (a,b) | `¬x(a,t) ∨ ¬x(b,t)` | 10 klauzola për çift |
| (4) bashkë (a,b) | `x(a,t) ↔ x(b,t)` | 20 klauzola për çift |
| (5) gjinia | `\|Σ_M x(i,t) − Σ_F x(i,t)\| ≤ 3` | shih më poshtë |

**Kufizimi gjinor.** Janë implementuar dy përkthime ekuivalente:
- **PB e përgjithshme:** `|F| − D ≤ Σ_M x + Σ_F ¬x ≤ |F| + D` (me `x = 1 − ¬x`).
- **Me kufij (e paracaktuar):** kufizimi (2) detyron `m + f = 10` në çdo model, prandaj
  `|m − f| ≤ 3 ⇔ 4 ≤ m ≤ 6`, kardinalitet vetëm mbi meshkujt.

**Kardinaliteti.** Përdoret sequential counter dydrejtimësh, i implementuar nga ne. Regjistrat `R(i,j)` ⇔
"të paktën j nga i literalet e para janë të vërtetë" kodohen në të dy drejtimet, dhe kufijtë jepen me dy
klauzola njësi: `¬R(n, hi+1)` dhe `R(n, lo)`.

Pse u zgjodh:
- Madhësia është `O(n·K)`, ndërsa kodimi naiv i "≤ 10 nga 100" kërkon `C(100,11) ≈ 1.4·10¹⁴` klauzola.
- Unit propagation mbi të është efikase.
- Një numërues i vetëm shërben për të dy kufijtë: 1 045 variabla ndihmëse për "saktësisht 10 nga 100",
  kundrejt 1 800 të PySAT. Çmimi është më shumë klauzola: 4 071 kundrejt 3 600.
- Saktësia e tij verifikohet me brute force për çdo `n ≤ 6` dhe çdo çift kufijsh.

**Shpjegimi i UNSAT.** Çdo grup klauzolash merr një selektor. Solver-i zgjidh nën supozimet `{s_g}` dhe
në rast UNSAT kthen një *core*, i cili minimizohet me heqje një nga një.

## 2. Rezultatet në shembujt e testimit

| Shembulli | Pritet | Solver-i | Variabla | Klauzola | Zgjidhja (ms) | Konflikte | Core | Analiza paraprake |
|---|---|---|---|---|---|---|---|---|
| Pa çifte të kufizuara | SAT | SAT | 14,740 | 57,920 | 6.3 | 194 | – | ✅ |
| Me çifte të papajtueshme (80) | SAT | SAT | 14,740 | 58,720 | 14.8 | 281 | – | ✅ |
| Me çifte që rrinë bashkë (40) | SAT | SAT | 14,740 | 58,720 | 7.4 | 183 | – | ✅ |
| Kufizim gjinor i ngushtë (60 M / 40 F) | SAT | SAT | 15,440 | 61,220 | 8.7 | 246 | – | ✅ |
| Kombinim i plotë | SAT | SAT | 14,740 | 58,920 | 4.8 | 92 | – | ✅ |
| UNSAT: zinxhir kontradiktor | UNSAT | UNSAT | 14,740 | 58,470 | 2.7 | 21 | 4 | ❌ |
| UNSAT: 11 mysafirë duhet bashkë | UNSAT | UNSAT | 14,740 | 58,120 | 13.4 | 37 | 21 | ❌ |
| UNSAT: 7 meshkuj duhet bashkë | UNSAT | UNSAT | 14,740 | 58,040 | 5.0 | 45 | 17 | ❌ |
| UNSAT: 70 meshkuj / 30 femra | UNSAT | ⏱ pa përfundim | 16,140 | 63,320 | 20,007 | 199,224 | – | ❌ numri i meshkujve |
| UNSAT: 99 mysafirë | UNSAT | ⏱ pa përfundim | 14,620 | 57,444 | 20,007 | 265,607 | – | ❌ mysafirë ≠ vende |

- **Për çdo rast SAT, vendosja u verifikua në mënyrë të pavarur:** të 5 kufizimet u kontrolluan drejtpërdrejt
  mbi vendosjen, pa përdorur CNF-në.
- **Core i "zinxhirit kontradiktor" ka 4 kufizime:** `#1~#2`, `#2~#3`, `#1≠#3`, plus "mysafiri #1 ulet në
  saktësisht një tavolinë". Ky i fundit nevojitet sepse pa të #1 mund të mos ulej fare.
- **Dy rastet aritmetike janë variante të parimit *pigeonhole*.** Çdo vërtetim me rezolucion për to ka
  gjatësi eksponenciale (Haken, 1985), prandaj CDCL nuk përfundon. Aplikacioni raporton "pa përfundim"
  dhe **nuk** pretendon UNSAT nga solver-i. Vërtetimi aritmetik shfaqet veçmas, i shënuar qartë si
  analizë paraprake, jo si rezultat i solver-it.

## 3. Krahasimi i enkodimeve (instanca "Kombinim i plotë")

| Enkodimi | Gjinia | Statusi | Variabla | Klauzola | Zgjidhja (ms) | Konflikte |
|---|---|---|---|---|---|---|
| Sequential counter dydrejtimësh (yni) | kufij | SAT | 14,740 | 58,920 | 19.5 | 92 |
| Sequential counter (PySAT) | kufij | SAT | 23,480 | 50,520 | 44.5 | 770 |
| Totalizer (PySAT) | kufij | SAT | 20,160 | 148,300 | 31.4 | 219 |
| Sorting network (PySAT) | kufij | SAT | 81,600 | 126,520 | 5,195.2 | 36,372 |
| Cardinality network (PySAT) | kufij | SAT | 60,960 | 95,560 | 70.2 | 231 |
| Modulo totalizer (PySAT) | kufij | SAT | 14,240 | 54,800 | 2,187.5 | 28,939 |
| k-Modulo totalizer (PySAT) | kufij | SAT | 12,990 | 43,790 | 5,130.8 | 74,183 |
| Sequential counter dydrejtimësh (yni) | PB | SAT | 51,140 | 203,550 | 279.2 | 1,733 |
| Totalizer (PySAT) | PB | SAT | 27,880 | 230,520 | 231.0 | 2,997 |

Në instancën "60 M / 40 F" (gjinia e ngushtë), sequential counter ynë me kufij zgjidhi në 8.7 ms
(246 konflikte). Me kufij, PySAT seqcounter mori 225 ms, Totalizer 589 ms, dhe k-Modulo totalizer nuk
përfundoi për 20 s. Me formën PB, katër nga shtatë enkodimet nuk përfunduan për 20 s.

## 4. Përfundime

1. **Modelimi ka më shumë rëndësi se enkodimi.** Forma gjinore "me kufij" është 3–3.5× më e vogël se PB-ja
   e përgjithshme. Në instancën e ngushtë ishte afro 900× më e shpejtë (8.7 ms kundrejt 7.7 s me të njëjtin
   enkodim). Arsyeja është madhësia e numëruesit: forma me kufij numëron vetëm meshkujt deri në 7, ndërsa
   forma PB numëron 100 literale deri në ≈ 53.
2. **Numri më i vogël i klauzolave nuk do të thotë zgjidhje më e shpejtë.** k-Modulo totalizer ka formulën më
   të vogël, por është ndër më të ngadaltët. Kodimet sequential counter dhe totalizer, të cilat e propagojnë
   kardinalitetin mirë me unit propagation, ishin më të qëndrueshmet.
3. **SAT dhe UNSAT logjike zgjidhen në milisekonda**, dhe *unsat core* i minimizuar jep një shpjegim të
   kuptueshëm të kontradiktës.
4. **Kufizimi i metodës:** kontradiktat e numërimit (*pigeonhole*) janë eksponencialisht të vështira për
   CDCL. Një solver pseudo-Boolean me *cutting planes* do t'i vërtetonte menjëherë, por kjo del jashtë
   teknikës SAT të kërkuar këtu.
