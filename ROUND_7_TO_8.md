# From Round 7 (Heat Diffusion) to Round 8 (Elbe River Hydraulics)

In **Round 7** ("Fight Against Float"), we demonstrated that Red-Black decoupled integer sweeps solve **1D thermal pipes (2M steps in 15.8 ms)** and **2D chip heat grids (100k steps in 8.6 ms)** with **zero drift**.

In **Round 8**, we transition from linear diffusion on uniform grids to **nonlinear, coupled shallow-water river hydraulics** on a real 340-cell Elbe estuary grid (`16` sea reach + `308` Osteriff–Kollmar core cells + `16` inland reach).

## Why Round 8 Is a Harder Numerical Problem

| Dimension | Round 7 (1D/2D Diffusion) | Round 8 (Elbe S1 Baseline) |
| :--- | :--- | :--- |
| **Physics & PDE** | Linear heat conduction ($\partial_t T = \alpha \nabla^2 T$) | Coupled mass & momentum conservation with nonlinear riverbed/foreland geometry |
| **Domain Geometry** | Uniform synthetic 1D pipe / 2D grid | Tapered estuary (`420 m` → `190 m` width) with a `+1.75 m NHN` DGM foreland threshold |
| **Conservation Mechanism** | Symmetric integer stencil exchange | Exact `253/512` rational face-remainder ledger (`|r| < 512`) + donor-cell protection |
| **Throughput (Single Core C)** | `15.8 ms` (2M steps, 1D pipe) | `~548 MCells/s` (`92.4 ms` for `50,000` cells × `1,000` steps) with **`0` ticks** balance error |
| **Formal Verification** | Lean 4 discrete conservation theorem | Extended Lean 4 conservation proof (`ConservationProof.lean`) + SHA-256 golden vectors |

## Why Round 8 Starts as a Clean Baseline

Before adding variable North Sea storm surges, inland river runoff, rainfall drainage, lunar spring/neap cycles, and Coriolis lateral deflection (Rounds 9–11+), Round 8 isolates the **pure hydraulic integer core** so numerical conservation (`0` ticks error) can be verified independently from external forcings.

* **Run the 1-click demo & offline viewers:** `python3 start_demo.py`
* **Run the fair `float64` vs. `int64` comparison:** `python3 bench_fp64_vs_int.py`
* **Run the C `int64`/`__int128` scaling benchmark (340 → 50,000 cells):** `python3 bench_scale_c.py`

## Speed vs. Baseline Comparison (340 Elbe Cells, Single CPU Core)

To make the performance tradeoff transparent without cherry-picking, we measure three tiers on the exact same 340-cell Elbe grid (`python3 bench_speed_vs_baseline.py`):

| Implementation Tier | Throughput (`MCells/s`) | Speedup vs. Python Baseline | Mass Balance & Determinism |
| :--- | ---: | ---: | :--- |
| **1. Python Exact Reference** (`elbe_bench_r8.py`) | `~3.5 MCells/s` | `1.0x` (baseline) | `0` ticks error (portable reference oracle) |
| **2. Compiled C `float64`** (`gcc -O3 -fno-fast-math`) | `~1,475 MCells/s` | `~420x` | Small drift (`~10⁻⁸ m³`), swallows tiny inflows, thread-order dependent |
| **3. Compiled C `int64`/`__int128`** (`253/512` ledger) | `~548 MCells/s` | `~155x` | **`0` ticks error**, 100% inflow capture, **bitwise identical across threads & GPU** |
