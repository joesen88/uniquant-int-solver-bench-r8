#!/usr/bin/env python3
"""Direct Round 7 vs. Round 8 comparison in the exact Round 7 benchmark format."""
import ctypes
import json
import math
import subprocess
import time
from pathlib import Path

root = Path(__file__).resolve().parent
so_path = root / "libbench_core.so"
if not so_path.exists():
    subprocess.run(["gcc", "-O3", "-march=native", "-fno-fast-math", "-shared", "-fPIC",
                    str(root / "bench_core.c"), "-o", str(so_path), "-lm"], check=True)

lib = ctypes.CDLL(str(so_path))
P64 = ctypes.POINTER(ctypes.c_int64)
lib.step_int64.restype = ctypes.c_int64
lib.step_int64.argtypes = [ctypes.c_int, ctypes.c_int, P64, P64, P64, P64]

SCALE = 1 << 24

def run_python_float64_elbe(cells: int, steps: int) -> float:
    """Pure Python Float64 baseline on the exact 340-cell Elbe shallow-water equations."""
    dt = 253.0 / 512.0
    vol = [10000.0] * cells
    flow = [-16.0] * (cells + 1)
    zb = [-7.5 + 3.8 * i / cells for i in range(cells)]
    t0 = time.perf_counter()
    for s in range(1, steps + 1):
        sea = 2.0 * math.sin(2.0 * 3.141592653589793 * s / 256.0)
        for f in range(cells):
            left = (10000.0 + sea * 200.0) if f == 0 else (zb[f - 1] + vol[f - 1] / 128.0)
            right = zb[f] + vol[f] / 128.0
            flow[f] = (flow[f] + 0.25 * (left - right)) * (15.0 / 16.0)
        flow[cells] = -16.0
        for i in range(cells):
            vol[i] += dt * (flow[i] - flow[i + 1])
    return (time.perf_counter() - t0) * 1000.0

def run_native_int64_elbe(cells: int, steps: int) -> tuple[float, int]:
    """Compiled C (-O3) exact int64/int128 Elbe kernel."""
    vol = (ctypes.c_int64 * cells)(*([10000 * SCALE] * cells))
    flow = (ctypes.c_int64 * (cells + 1))(*([-16 * SCALE] * (cells + 1)))
    rem = (ctypes.c_int64 * (cells + 1))(*([0] * (cells + 1)))
    zb = (ctypes.c_int64 * cells)(*([int((-7.5 + 3.8 * i / cells) * SCALE) for i in range(cells)]))
    init_sum = sum(vol)
    t0 = time.perf_counter()
    b_delta = lib.step_int64(cells, steps, vol, flow, rem, zb)
    ms = (time.perf_counter() - t0) * 1000.0
    drift = (sum(vol) - init_sum) - b_delta
    return ms, drift

# Case A: 340 Elbe Cells, 20,000 steps (6.8M cell-steps)
py_ms_340 = run_python_float64_elbe(340, 20_000)
c_ms_340, drift_340 = run_native_int64_elbe(340, 20_000)

# Case B: 3,400 Elbe Cells (10x finer), 5,000 steps (17.0M cell-steps)
py_ms_3400 = run_python_float64_elbe(3_400, 5_000)
c_ms_3400, drift_3400 = run_native_int64_elbe(3_400, 5_000)

report = {
    "round_7_reference": {
        "1D_thermal_pipe_2M_steps_ms": 15.8,
        "2D_chip_grid_100k_steps_ms": 8.6,
        "physics": "Linear heat diffusion (no momentum, no boundaries, no remainder ledger)",
    },
    "round_8_measured": [
        {
            "case": "Elbe 1D Channel (340 cells, 20k steps)",
            "float64_python_ms": round(py_ms_340, 1),
            "round8_native_o3_ms": round(c_ms_340, 2),
            "speedup_vs_float64_python": f"{round(py_ms_340 / c_ms_340)}x",
            "int64_drift_ticks": drift_340,
        },
        {
            "case": "Elbe High-Res Grid (3,400 cells, 5k steps)",
            "float64_python_ms": round(py_ms_3400, 1),
            "round8_native_o3_ms": round(c_ms_3400, 2),
            "speedup_vs_float64_python": f"{round(py_ms_3400 / c_ms_3400)}x",
            "int64_drift_ticks": drift_3400,
        },
    ],
}
print(json.dumps(report, indent=2))
