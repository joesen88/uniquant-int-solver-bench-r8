# UNIQUANT Integer Solver Benchmark — Round 8 (Elbe S1 Hydraulics)

**Zero floating-point mass drift (`0` ticks balance error) across 325,120 real Elbe tidal steps.**

This repository contains the standalone, zero-dependency reproduction kit and interactive offline HTML5 viewers for **Round 8 of the Fight Against Float**.

## What is inside?

1. **`elbe_bench_r8.py`** — Reproducible Python 3.10+ benchmark comparing exact integer ledger arithmetic (`253/512` rational face transfers with signed remainder registers `|r| < 512` and piecewise DGM foreland storage above `+1.75 m NHN`) against a standard trapezoidal channel and IEEE-754 `float32`. Includes verified SHA-256 golden vectors from the 14-case `S1-Integer-V5` production run (`325,120` steps in `9.08 s` on 2 CPU threads).
2. **`elbe_pegel_viewer.py`** — One-command generator for a self-contained offline HTML5 tidal gauge & flow viewer across 340 cells (`16` sea reach + `308` core cells from Osteriff to Kollmar + `16` inland reach), including a toggleable **Coriolis lateral tilt preview**.
3. **`elbe_vision_erklaerung.html`** — Zero-install visual explainer (double-click in any browser) covering the integer remainder ledger, the `+1.75 m` Elbe foreland threshold, lunar spring/neap contrast, and Coriolis deflection.

## Quick Start (No External Dependencies Required)

```bash
# 1. Run contract self-tests & verify V5 production golden vectors
python3 elbe_bench_r8.py --phase 1

# 2. Run the 340-cell Round 8 benchmark and open the interactive viewer
python3 elbe_bench_r8.py --round 8 --open

# 3. Generate and open the dynamic 6-station Elbe gauge viewer
python3 elbe_pegel_viewer.py
```

## Verified Production Benchmark Summary (`S1-Integer-V5`)

| Metric | Verified Value |
| :--- | :--- |
| **Grid Resolution** | 340 cells (`16` sea + `308` Osteriff–Kollmar core + `16` inland) |
| **Total Steps Executed** | `325,120` steps across 14 real tidal cases (`min_01`–`p98_04`, `random_01`–`random_06`) |
| **CPU Wall-Clock Time** | `9.085 s` total on 2 CPU threads (`35,265.4 steps/sec`, `~28.4 µs/step`) |
| **Volume Balance Error** | `0` ticks (`volume_conservation_exact: true` in all 14 runs) |
| **Linear Solver Passes** | `1` pass per step (`max certificate ratio: 0.1489 – 0.2908`) |
