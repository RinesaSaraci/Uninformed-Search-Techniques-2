# AI Algorithms – Interactive Problem Solver

Projekt për lëndën **Inteligjenca Artificiale**. Katër probleme zgjidhen me katër teknika të IA-së
në një aplikacion interaktiv Streamlit.

| # | Problemi | Teknika | Statusi |
|---|----------|---------|---------|
| 1 | Blocked N-Queens | A* Search (4 heuristika) | ✅ gati – [raporti](docs/nqueens_report.md) |
| 2 | SAT – Party Seating | SAT (CNF + PySAT) | ✅ gati – [raporti](docs/sat_report.md) |
| 3 | Killer Sudoku | Constraint Programming | në zhvillim |
| 4 | Torso Decompositions | Metaheuristika / Local Search | në zhvillim |

## Instalimi dhe ekzekutimi

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
pytest                            # testet
```

## Arkitektura

```
app.py                      Pika hyrëse: konfigurimi, tema, navigimi
ai_solver/                  Logjika e algoritmeve – Python i pastër, pa Streamlit
  common/                   SolverResult, Status, Timer, TraceRecorder, Budget, RNG me seed
  nqueens/                  Moduli 1 – A*
  sat_seating/              Moduli 2 – kodimi CNF dhe zgjidhja SAT
  killer_sudoku/            Moduli 3 – programim me kufizime
  torso/                    Moduli 4 – metaheuristika
ui/                         Ndërfaqja grafike
  registry.py               Lista e moduleve (burim i vetëm për navigimin dhe dashboard-in)
  components.py             Komponentë të përbashkët: header, tab-et teorike, butonat,
                            rezultatet/statistikat, shikuesi i hapave
  state.py                  session_state me hapësirë emrash për secilin modul
  theme.py                  Stili CSS
  pages/                    Një faqe për secilin modul + dashboard
tests/                      pytest: bërthama e përbashkët, smoke test i faqeve, testet e moduleve
scripts/                    Skripte eksperimentesh (nqueens_benchmark.py, sat_benchmark.py)
docs/                       Raportet e moduleve
.streamlit/config.toml      Tema e Streamlit
```

### Parimet e ndarjes

- **`ai_solver` nuk importon kurrë Streamlit.** Çdo algoritëm testohet me pytest dhe mund të
  përdoret edhe jashtë aplikacionit.
- **Çdo solver kthen `SolverResult`** me `status`, `solution`, `objective`, `stats` (numërues
  realë), `elapsed_s`, `trace` dhe `params` (për riprodhueshmëri). Kështu UI-ja i shfaq
  rezultatet në të njëjtën mënyrë për të katër problemet.
- **`Status` dallon garancitë:** `OPTIMAL` dhe `INFEASIBLE` përdoren vetëm kur algoritmi e
  vërteton; përndryshe `FEASIBLE` ose `LIMIT_REACHED`.
- **Riprodhueshmëria:** çdo gjenerim i rastit merr një `seed` (`make_rng`).
- **Modulet janë të pavarura:** secili ka package-in, faqen, gjendjen (namespace) dhe testet e veta.

### Integrimi i një moduli të ri

1. Implementohet logjika në `ai_solver/<moduli>/` duke kthyer `SolverResult`.
2. Faqja `ui/pages/<moduli>_page.py` përdor komponentët nga `ui/components.py`.
3. Shtohen testet në `tests/test_<moduli>.py` (përfshirë rastet pa zgjidhje).
4. Në `ui/registry.py` vendoset `ready=True`.
