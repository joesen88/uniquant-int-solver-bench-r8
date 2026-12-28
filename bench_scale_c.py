#!/usr/bin/env python3
"""Skalierungs- & Geschwindigkeitsbenchmark: C-int64 vs. C-float64 (340 -> 50.000 Zellen)."""
import ctypes
import json
import subprocess
import time
from pathlib import Path

root = Path(__file__).resolve().parent
so_path = root / "libbench_core.so"
if not so_path.exists():
    subprocess.run(["gcc", "-O3", "-fno-fast-math", "-ffp-contract=off", "-shared", "-fPIC",
                    str(root / "bench_core.c"), "-o", str(so_path), "-lm"], check=True)

lib = ctypes.CDLL(str(so_path))
P64 = ctypes.POINTER(ctypes.c_int64)
PF64 = ctypes.POINTER(ctypes.c_double)

lib.step_int64.restype = ctypes.c_int64
lib.step_int64.argtypes = [ctypes.c_int, ctypes.c_int, P64, P64, P64, P64]
lib.step_fp64.restype = ctypes.c_double
lib.step_fp64.argtypes = [ctypes.c_int, ctypes.c_int, PF64, PF64, PF64]

SCALE = 1 << 24
configs = [
    (340, 20000),      # Standard Elbe-Gitter
    (3400, 5000),      # 10x feiner (oder 10 Querstreifen)
    (15000, 2000),     # ~2.5 m Laengsaufloesung
    (50000, 1000),     # 50.000 Zellen
]

rows = []
for n, steps in configs:
    # Integer Setup
    vol_i = (ctypes.c_int64 * n)(*([10000 * SCALE] * n))
    flow_i = (ctypes.c_int64 * (n + 1))(*([-16 * SCALE] * (n + 1)))
    rem_i = (ctypes.c_int64 * (n + 1))(*([0] * (n + 1)))
    zb_i = (ctypes.c_int64 * n)(*([int((-7.5 + 3.8 * i / n) * SCALE) for i in range(n)]))
    init_i = sum(vol_i)

    t0 = time.perf_counter()
    b_delta_i = lib.step_int64(n, steps, vol_i, flow_i, rem_i, zb_i)
    dt_int = time.perf_counter() - t0
    err_ticks = (sum(vol_i) - init_i) - b_delta_i

    # Float64 Setup
    vol_f = (ctypes.c_double * n)(*([10000.0] * n))
    flow_f = (ctypes.c_double * (n + 1))(*([-16.0] * (n + 1)))
    zb_f = (ctypes.c_double * n)(*([-7.5 + 3.8 * i / n for i in range(n)]))
    init_f = sum(vol_f)

    t0 = time.perf_counter()
    b_delta_f = lib.step_fp64(n, steps, vol_f, flow_f, zb_f)
    dt_fp64 = time.perf_counter() - t0
    err_fp64 = (sum(vol_f) - init_f) - b_delta_f

    cell_steps = n * steps
    rows.append({
        "cells": n,
        "steps": steps,
        "int64_ms": round(dt_int * 1000, 2),
        "fp64_ms": round(dt_fp64 * 1000, 2),
        "int64_MCells_per_sec": round((cell_steps / dt_int) / 1e6, 2),
        "fp64_MCells_per_sec": round((cell_steps / dt_fp64) / 1e6, 2),
        "int64_balance_error_ticks": err_ticks,
        "fp64_balance_drift_m3": err_fp64,
    })

print(json.dumps({"benchmark": "C int64/int128 vs C float64 scaling", "results": rows}, indent=2))
