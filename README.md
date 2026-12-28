# UNIQUANT Integer Solver Benchmark — Round 8 (Elbe S1 Hydraulics)

**Zero floating-point mass drift (`0` ticks balance error) across 325,120 real Elbe tidal steps — starting with a clean, verifiable baseline before adding real-world external forces.**

## 1-Command Quick Start (Zero External Dependencies)

```bash
# Run contract self-tests, fair float64-vs-int comparison, and open both offline HTML5 viewers:
python3 start_demo.py
```

## Why Round 8 Is a Deliberate "Clean Baseline"

Throwing every physical force into a solver on day one makes it impossible to separate numerical rounding drift from model physics. In **Round 8**, we intentionally leave complex external forcings out to verify the exact integer core first:

* **Round 8 (Now — Clean Baseline):** 340-cell Elbe grid, `253/512` rational face-remainder ledger (`|r| < 512`), piecewise DGM foreland threshold (`+1.75 m NHN`), fair `float64` vs. `int64` comparison, compiled C kernel (`~548 MCells/s`), and Lean 4 conservation proof.
* **Round 9 (Tides & Tidal Flats):** Real North Sea tidal ranges, storm surges, and wetting/drying tidal flats (*Watt*).
* **Round 10 (Runoff & Section Balances):** Variable inland river discharge (*Oberwasser*) and rainfall/drainage inflows across 5 Elbe sections.
* **Round 11+ (Moon & Coriolis):** Lunar spring/neap gravitational forcing and lateral Coriolis deflection (north Schleswig-Holstein vs. south Lower Saxony bank tilt).

## Repository Contents

* **`start_demo.py`** — One-command runner executing self-tests, the `float64` vs. `int` benchmark, and opening both offline HTML5 viewers.
* **`elbe_bench_r8.py` & `elbe_bench_r8.html`** — 340-cell Round 8 benchmark and interactive longitudinal/time-series viewer.
* **`elbe_vision_erklaerung.html`** — Interactive 4-step visual explainer (Integer Remainder Ledger, `+1.75 m` Foreland, Moon Phases, Coriolis Tilt).
* **`bench_fp64_vs_int.py`** — Fair 3-regime comparison against conservative `float64` (standard tide, `10^9 m^3` mantissa swamping, and parallel reduction associativity).
* **`bench_core.c` & `bench_scale_c.py`** — Compiled C `int64`/`__int128` vs. `double` throughput benchmark scaling from `340` to `50,000` cells (`~548 MCells/s`, `0` ticks error).
* **`ConservationProof.lean`** — Formal Lean 4 proof of exact discrete volume conservation.
