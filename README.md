# Integer-Exact Shallow-Water Solver Benchmark — Round 8 (v0.8)

This benchmark simulates coupled river flow and water levels using only signed 64-bit and 128-bit integers (`int64_t` / `__int128`) instead of floating-point decimals (`Float64`). Every fractional flux is tracked in a `253/512` remainder ledger, so total water volume stays exact (`drift = 0`).

## Direct Comparison: Round 7 (Heat Diffusion) vs. Round 8 (Elbe River Hydraulics)

In [Round 7](https://github.com/joesen88/uniquant-int-solver-bench-r7), we solved **linear heat diffusion** (`15.8 ms` for 2M 1D steps; `8.6 ms` for 100k 2D steps). In **Round 8**, we step up to **coupled nonlinear shallow-water hydraulics** on a 340-cell Elbe estuary grid — starting with a clean baseline (no external weather/astronomical forces yet) to verify the core hydraulic solver first.

### Measured Results (Single CPU Core — `python3 bench_vs_r7.py`)

* **Elbe 1D Channel (340 cells, 20k steps):** ~`12.6 ms` Native `-O3` (`int64_t`) vs. Python `Float64` baseline (`~538 MCells/s` | Drift: **`0` ticks**)
* **Elbe High-Res Grid (3,400 cells, 5k steps):** ~`31.1 ms` Native `-O3` (`int64_t`) vs. Python `Float64` baseline (`~547 MCells/s` | Drift: **`0` ticks**)
* **C `int64` vs. C `float64` (`python3 bench_scale_c.py`):** `548 MCells/s` (exact `0` ticks, bitwise identical across threads) vs. `1,503 MCells/s` (`float64`, non-associative across threads, swallows `100%` of `5e-8 m³/step` inflows in `10⁹ m³` estuaries)

## What Changed in Round 8

1. **From Diffusion to Coupled Mass & Momentum:** Replaces single-variable heat conduction with two-equation shallow-water flow (`volume` + `discharge`) and a `+1.75 m NHN` foreland storage threshold.
2. **Exact `253/512` Face-Remainder Ledger:** Stores signed fractional remainders (`|r| < 512`) on every cell face so zero water is lost over long runs.
3. **Formal Proof in Lean 4 (`ConservationProof.lean`):** Confirms exact discrete volume conservation across interior exchanges.

## How to Run It Yourself

```bash
git clone https://github.com
cd uniquant-int-solver-bench-r8
python3 start_demo.py        # Runs self-tests, float64-vs-int comparison & opens offline viewers
python3 bench_vs_r7.py       # Runs the direct Round 7 vs. Round 8 speed table
```
