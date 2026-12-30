# Integer-Exact Shallow-Water Solver Benchmark — Round 8 (v0.8)

> **Live Interactive Browser Demo (no install required):**  
> **[Open Elbe River Wave & Drift Viewer Online](https://github.io)**  
> *(Or open `index.html` / `demo/Round8.html` directly by double-clicking after cloning.)*


This benchmark simulates coupled river flow and water levels using only signed 64-bit and 128-bit integers (`int64_t` / `__int128`) instead of floating-point decimals (`Float64`). Every fractional flux is tracked in a `253/512` remainder ledger, so total water volume stays exact (`drift = 0`).

## Measured Results (Single CPU Core — `python3 bench_vs_r7.py`)

| Benchmark Case | Float64 (Python) | Round 8 Native `-O3` | Speedup vs. Float64 (Python) | Throughput (`MCells/s`) | Int64 Drift |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Elbe 1D Channel** (340 cells, 20k steps) | 618.3 ms | **13.58 ms** | **46x faster** | **501 MCells/s** | **0 (exact)** |
| **Elbe High-Res Grid** (3,400 cells, 5k steps) | 1,925.0 ms | **32.13 ms** | **60x faster** | **529 MCells/s** | **0 (exact)** |
| *Reference: Round 7 1D Heat Pipe (33 cells, 2M steps)* | *7,061.0 ms* | *15.80 ms* | *448x faster* | *4,177 MCells/s* | *0 (exact)* |

### What this comparison shows at a glance
* **46x – 60x faster than Python `Float64`** on the exact same coupled shallow-water equations (`python3 bench_vs_r7.py`), with **0 ticks mass drift**.
* **Round 7 vs. Round 8 (`4,177` vs. `529 MCells/s`):** Round 7 solved a single linear diffusion equation (`33` cells). Round 8 solves **coupled mass + momentum + `253/512` remainder division** across `340–50,000` Elbe cells — retaining ~13% of raw diffusion throughput while solving full conservative river hydraulics with **0 ticks balance error**.
* **C `int64` vs. C `float64` (`python3 bench_scale_c.py`):** `548 MCells/s` (exact `0` ticks, bitwise identical across threads) vs. `1,503 MCells/s` (`float64`, non-associative across threads, swallows `100%` of `5e-8 m³/step` inflows in `10⁹ m³` estuaries).

## What Changed in Round 8

1. **From Diffusion to Coupled Mass & Momentum:** Replaces single-variable heat conduction with two-equation shallow-water flow (`volume` + `discharge`) and a `+1.75 m NHN` foreland storage threshold.
2. **Exact `253/512` Face-Remainder Ledger:** Stores signed fractional remainders (`|r| < 512`) on every cell face so zero water is lost over long runs.
3. **Formal Proof in Lean 4 (`ConservationProof.lean`):** Confirms exact discrete volume conservation across interior exchanges.

## How to Run It Yourself

```bash
git clone https://github.com
cd uniquant-int-solver-bench-r8
python3 start_demo.py        # Runs self-tests, float64-vs-int comparison & opens offline viewers
python3 bench_vs_r7.py       # Reproduces the exact Round 7 vs. Round 8 speed table above
```