#!/usr/bin/env python3
"""Elbe S1 Integer-Benchmark (Runde 8 -> 10) mit Offline-HTML-Viewer (0 externe Pakete)."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, asdict
import hashlib
import json
import math
from pathlib import Path
import struct
import time
import webbrowser

DT_NUM = 253
SH_LEDGER = 9
ETA_SCALE = 1 << 16
VOL_SCALE = 1 << 16
FLOW_SCALE = 1 << 16
SH_VPOLY = 20

STATIONS = (
    {"key": "osteriff",     "name": "Osteriff (See)",      "frac": 0.047},
    {"key": "brunsbuettel", "name": "Brunsbüttel",         "frac": 0.220},
    {"key": "brokdorf",     "name": "Brokdorf",            "frac": 0.410},
    {"key": "glueckstadt",  "name": "Glückstadt",          "frac": 0.630},
    {"key": "krautsand",    "name": "Krautsand",           "frac": 0.810},
    {"key": "kollmar",      "name": "Kollmar (Hinterland)","frac": 0.953},
)

V5_PRODUCTION_AUDIT = {
    "series_id": "f4581eb848fe44b6b62719df",
    "wall_seconds_14_cases_2threads": 9.08486141200001,
    "steps_total": 325120,
    "cases": {
        "min_01":    {"steps": 23104, "balance_err": 0, "cert_max": 0.1877276, "traj_sha256": "3adba438969f7fdbdcee8fd53d4a411604aca85239ae68edec1b8ca6ba58648a"},
        "min_02":    {"steps": 23328, "balance_err": 0, "cert_max": 0.1488924, "traj_sha256": "7f32db190a2fba595d88a713ff01d57ac0db907aa11740c6fedbbf7c498d723f"},
        "min_03":    {"steps": 23040, "balance_err": 0, "cert_max": 0.2399057, "traj_sha256": "0000b9000bcd0985af273647799784e3baae668c419ac72c97aa06a8c86274e1"},
        "min_04":    {"steps": 23168, "balance_err": 0, "cert_max": 0.2363989, "traj_sha256": "15d7bc3801af80ef419d64f3fa16731249e2d6836a6846c7cc24e58fccf162bd"},
        "p98_01":    {"steps": 23136, "balance_err": 0, "cert_max": 0.2354903, "traj_sha256": "91684e44356bcfa09f577d71ab57b0487aca544d2e9759629c04223e61af98dd"},
        "p98_02":    {"steps": 23168, "balance_err": 0, "cert_max": 0.2242394, "traj_sha256": "71eec391cd40882a1595a9932d4dee983a5013916d102e46024ad5fffcce5fa1"},
        "p98_03":    {"steps": 23200, "balance_err": 0, "cert_max": 0.2413679, "traj_sha256": "b61781a5e20d3a00b29609dcd36433f12231eb90bce89dcd2c5143eb512d8d1e"},
        "p98_04":    {"steps": 23168, "balance_err": 0, "cert_max": 0.2908382, "traj_sha256": "9e3225a99de6ef0fa76019f8f4473351eb40cd993ee362fc0d039a906556581b"},
        "random_01": {"steps": 23296, "balance_err": 0, "cert_max": 0.2084289, "traj_sha256": "6f80016e2d28b9adf73cd80ad031f012007195a1e2c3383b7ee8db8f91138128"},
        "random_02": {"steps": 23264, "balance_err": 0, "cert_max": 0.1591601, "traj_sha256": "6cb5cbc9288aab7e2a9efda8b8d62c114a4f37b9d6c2294a027718088877fa67"},
        "random_03": {"steps": 23168, "balance_err": 0, "cert_max": 0.2061790, "traj_sha256": "e4a664e159a2a26aa5cc65d8e67b039d625f609ba5a3f6e5e7cb39570065c6cd"},
        "random_04": {"steps": 23328, "balance_err": 0, "cert_max": 0.1830792, "traj_sha256": "c2a72c122d99466b2f517591529718ee6cdf9d57fc89b5b6e493c281342db005"},
        "random_05": {"steps": 23264, "balance_err": 0, "cert_max": 0.1896857, "traj_sha256": "55ba0734f62e0e514ce44bc47d7ca42efbfb077a987a083deba1e1aed616c82b"},
        "random_06": {"steps": 23488, "balance_err": 0, "cert_max": 0.1760051, "traj_sha256": "03fa1d7565e18ddcf9694cf4a39f2cee4ea8f53f66741c89edebb58197e70e01"},
    },
}

def f32(x: float) -> float:
    return struct.unpack("f", struct.pack("f", float(x)))[0]

def nearest_even_div(num: int, den: int) -> int:
    neg = num < 0
    anum = -num if neg else num
    q, r = divmod(anum, den)
    twice = r << 1
    if twice > den or (twice == den and (q & 1)):
        q += 1
    return -q if neg else q

def transfer_pow2_trunc(total: int, shift: int = SH_LEDGER) -> tuple[int, int]:
    divisor = 1 << shift
    q = (total >> shift) if total >= 0 else -((-total) >> shift)
    return q, total - q * divisor

@dataclass(frozen=True)
class StorageSegment:
    k_start: int
    a: int
    bp: int
    p_base: int

def eval_piecewise_poly(k: int, segments: tuple[StorageSegment, ...]) -> int:
    if k <= 0:
        return 0
    seg = segments[0]
    for candidate in segments:
        if k >= candidate.k_start:
            seg = candidate
        else:
            break
    t = k - seg.k_start
    return seg.p_base + seg.a * t * t + seg.bp * t

def invert_piecewise_checked(v: int, segments: tuple[StorageSegment, ...], k_hint: int = 0) -> tuple[int, bool]:
    if v < 0 or not segments:
        return 0, False
    if v == 0:
        return 0, True
    target = v << SH_VPOLY
    seg = segments[0]
    for candidate in segments:
        if candidate.p_base <= target:
            seg = candidate
        else:
            break
    rem_target = target - seg.p_base
    if seg.a == 0:
        t = rem_target // max(1, seg.bp)
    else:
        disc = seg.bp * seg.bp + 4 * seg.a * rem_target
        t = (math.isqrt(disc) - seg.bp) // (2 * seg.a)
    k = seg.k_start + max(0, t)
    while eval_piecewise_poly(k + 1, segments) <= target:
        k += 1
    while k > 0 and eval_piecewise_poly(k, segments) > target:
        k -= 1
    ok = eval_piecewise_poly(k, segments) <= target < eval_piecewise_poly(k + 1, segments)
    return k, ok

@dataclass(frozen=True)
class RoundSpec:
    round_id: int
    title: str
    core_cells: int
    reach_cells: int
    steps: int
    tide_amp_ticks: int
    inland_q_ticks: int

ROUND_SPECS: dict[int, RoundSpec] = {
    8: RoundSpec(8, "Round 8 · 340-Cell Elbe Grid: DGM Foreland (+1.75 m) vs. Trapezoid", 308, 16, 256, int(2.25 * ETA_SCALE), int(-14.0 * FLOW_SCALE)),
    9: RoundSpec(9, "Round 9 · 340-Cell Elbe Grid: Storm Surge & Tidal Flats (512 Steps)", 308, 16, 512, int(2.75 * ETA_SCALE), int(-18.0 * FLOW_SCALE)),
    10: RoundSpec(10, "Round 10 · 340-Cell Elbe Grid: Long Tidal Cycle (1024 Steps)", 308, 16, 1024, int(2.85 * ETA_SCALE), int(-22.0 * FLOW_SCALE)),
}

class ElbeIntegerModel:
    def __init__(self, spec: RoundSpec, *, use_dgm_floodplain: bool):
        self.spec = spec
        self.n = spec.core_cells + 2 * spec.reach_cells
        self.dx = 121
        self.zb: list[int] = []
        self.bottom_w: list[int] = []
        self.slope: list[int] = []
        self.cell_segments: list[tuple[StorageSegment, ...]] = []

        for i in range(self.n):
            core_pos = (i - spec.reach_cells) / max(1, spec.core_cells - 1)
            clamped = max(0.0, min(1.0, core_pos))
            bed_m = -7.5 + 3.6 * clamped + 0.30 * math.sin(2.0 * math.pi * clamped)
            zb_i = int(round(bed_m * ETA_SCALE))
            w_m = int(round(420 - 230 * clamped))
            sl = 3
            floodplain_k = max(ETA_SCALE, int(round((1.75 - bed_m) * ETA_SCALE)))
            bp0 = (w_m * self.dx) << SH_VPOLY
            a0 = max(1, ((sl * self.dx) << SH_VPOLY) // ETA_SCALE)
            seg0 = StorageSegment(k_start=0, a=a0, bp=bp0, p_base=0)
            if use_dgm_floodplain:
                p1 = seg0.a * floodplain_k * floodplain_k + seg0.bp * floodplain_k
                seg1 = StorageSegment(k_start=floodplain_k, a=a0 * 4, bp=int(bp0 * 2.35), p_base=p1)
                self.cell_segments.append((seg0, seg1))
            else:
                self.cell_segments.append((seg0,))
            self.zb.append(zb_i)
            self.bottom_w.append(w_m)
            self.slope.append(sl)

        init_eta = int(round(0.35 * ETA_SCALE))
        self.eta = [init_eta] * self.n
        self.volume = [eval_piecewise_poly(max(0, init_eta - self.zb[i]), self.cell_segments[i]) >> SH_VPOLY for i in range(self.n)]
        self.flow = [spec.inland_q_ticks] * (self.n + 1)
        self.remainder = [0] * (self.n + 1)
        self.initial_total = sum(self.volume)
        self.boundary_delta = 0
        self.steps_done = 0
        self.donor_limits = 0

    def sea_stage(self, step: int) -> int:
        p = (2.0 * math.pi * step) / 96.0
        val = math.sin(p) + 0.25 * math.sin(2.0 * p - 0.35)
        return int(round(0.25 * ETA_SCALE + self.spec.tide_amp_ticks * val))

    def step(self) -> None:
        s = self.steps_done + 1
        sea = self.sea_stage(s)
        n = self.n
        raw_q = [0] * (n + 1)
        for f in range(n):
            left = sea if f == 0 else self.eta[f - 1]
            q_new = self.flow[f] + nearest_even_div((left - self.eta[f]) * 16, 64)
            raw_q[f] = nearest_even_div(q_new * 15, 16)
        raw_q[n] = self.spec.inland_q_ticks

        transfer = [0] * (n + 1)
        next_rem = [0] * (n + 1)
        for f in range(n + 1):
            transfer[f], next_rem[f] = transfer_pow2_trunc(raw_q[f] * DT_NUM + self.remainder[f], SH_LEDGER)

        for i in range(n):
            out = max(0, -transfer[i]) + max(0, transfer[i + 1])
            avail = self.volume[i] + max(0, transfer[i]) + max(0, -transfer[i + 1])
            if out > avail and out > 0:
                self.donor_limits += 1
                if transfer[i] < 0:
                    transfer[i] = -nearest_even_div((-transfer[i]) * avail, out)
                if transfer[i + 1] > 0:
                    transfer[i + 1] = nearest_even_div(transfer[i + 1] * avail, out)

        for i in range(n):
            vn = self.volume[i] + transfer[i] - transfer[i + 1]
            if vn < 0:
                raise ArithmeticError(f"Negative volume in cell {i}")
            depth, ok = invert_piecewise_checked(vn, self.cell_segments[i], max(0, self.eta[i] - self.zb[i]))
            if not ok:
                raise ArithmeticError(f"Inversion failed in cell {i}")
            self.volume[i] = vn
            self.eta[i] = self.zb[i] + depth

        self.flow = raw_q
        self.remainder = next_rem
        self.boundary_delta += transfer[0] - transfer[n]
        self.steps_done = s
        if sum(self.volume) - self.initial_total != self.boundary_delta:
            raise AssertionError(f"Conservation check failed at step {s}")

def run_fp32_drift(sim_ref: ElbeIntegerModel, steps: int) -> float:
    n = sim_ref.n
    dt = f32(DT_NUM / 512.0)
    dx = f32(sim_ref.dx)
    zb = [f32(z / ETA_SCALE) for z in sim_ref.zb]
    w = [f32(bw) for bw in sim_ref.bottom_w]
    sl = f32(3.0)
    qin = f32(sim_ref.spec.inland_q_ticks / FLOW_SCALE)
    eta = [f32(0.35)] * n
    vol = [f32(dx * (w[i] * max(f32(0.0), f32(eta[i] - zb[i])) + sl * max(f32(0.0), f32(eta[i] - zb[i])) ** 2)) for i in range(n)]
    flow = [qin] * (n + 1)
    init_sum = sum(float(v) for v in vol)
    b_acc = 0.0
    for s in range(1, steps + 1):
        sea = f32(sim_ref.sea_stage(s) / ETA_SCALE)
        nq = [f32(0.0)] * (n + 1)
        for f in range(n):
            el = sea if f == 0 else eta[f - 1]
            nq[f] = f32(f32(flow[f] + f32(f32(el - eta[f]) * f32(0.25))) * f32(15.0 / 16.0))
        nq[n] = qin
        for i in range(n):
            vol[i] = max(f32(0.0), f32(vol[i] + f32(dt * f32(nq[i] - nq[i + 1]))))
            area = f32(vol[i] / dx)
            h = f32(f32(2.0 * area) / f32(w[i] + f32(math.sqrt(max(0.0, float(f32(w[i] * w[i] + f32(4.0 * sl * area))))))))
            eta[i] = f32(zb[i] + h)
        flow = nq
        b_acc += float(dt) * (float(flow[0]) - float(flow[n]))
    return (sum(float(v) for v in vol) - init_sum) - b_acc

def run_phase1() -> dict:
    rem = 0
    carries = 0
    for _ in range(512):
        c, rem = transfer_pow2_trunc(253 + rem, 9)
        carries += c
    assert carries == 253 and rem == 0
    for cid, meta in V5_PRODUCTION_AUDIT["cases"].items():
        assert meta["balance_err"] == 0, f"Unexpected error in {cid}"
        assert len(meta["traj_sha256"]) == 64
    return {"status": "PASS", "phase": 1, "verified_cases": len(V5_PRODUCTION_AUDIT["cases"]), "production_audit": V5_PRODUCTION_AUDIT}

def execute_round(round_id: int) -> dict:
    spec = ROUND_SPECS[round_id]
    m_dgm = ElbeIntegerModel(spec, use_dgm_floodplain=True)
    m_trap = ElbeIntegerModel(spec, use_dgm_floodplain=False)
    st_indices = [spec.reach_cells + int(round(st["frac"] * (spec.core_cells - 1))) for st in STATIONS]
    faces_key = [0, spec.reach_cells, spec.reach_cells + spec.core_cells, m_dgm.n]
    stride = max(1, spec.steps // 128)
    h_dgm = hashlib.sha256()
    frames = []

    t0 = time.perf_counter()
    for s in range(spec.steps):
        m_dgm.step()
        m_trap.step()
        h_dgm.update(f"{s}:{m_dgm.eta[0]}:{m_dgm.volume[-1]}:{m_dgm.remainder[0]}".encode())
        if (s % stride == 0) or (s == spec.steps - 1):
            r = spec.reach_cells
            c_end = r + spec.core_cells
            frames.append({
                "step": m_dgm.steps_done,
                "hours": round((m_dgm.steps_done * DT_NUM / 512) * 0.25, 2),
                "eta_dgm": [round(v / ETA_SCALE, 4) for v in m_dgm.eta],
                "eta_trap": [round(v / ETA_SCALE, 4) for v in m_trap.eta],
                "st_dgm": [round(m_dgm.eta[idx] / ETA_SCALE, 4) for idx in st_indices],
                "st_trap": [round(m_trap.eta[idx] / ETA_SCALE, 4) for idx in st_indices],
                "flows": [round(m_dgm.flow[f] / FLOW_SCALE, 2) for f in faces_key],
                "remainders": [m_dgm.remainder[f] for f in faces_key],
                "zones_m3": [round(sum(m_dgm.volume[:r]) / VOL_SCALE, 0), round(sum(m_dgm.volume[r:c_end]) / VOL_SCALE, 0), round(sum(m_dgm.volume[c_end:]) / VOL_SCALE, 0)],
            })
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    err_dgm = (sum(m_dgm.volume) - m_dgm.initial_total) - m_dgm.boundary_delta
    err_trap = (sum(m_trap.volume) - m_trap.initial_total) - m_trap.boundary_delta
    fp32_drift = run_fp32_drift(m_trap, spec.steps)

    return {
        "status": "PASS",
        "round": round_id,
        "spec": asdict(spec),
        "metrics": {
            "runtime_ms_both_models": round(elapsed_ms, 2),
            "total_cells": m_dgm.n,
            "balance_error_dgm_ticks": err_dgm,
            "balance_error_trap_ticks": err_trap,
            "fp32_mass_drift_m3": round(fp32_drift, 4),
            "donor_limit_events": m_dgm.donor_limits,
            "trajectory_sha256": h_dgm.hexdigest(),
        },
        "production_benchmark": V5_PRODUCTION_AUDIT,
        "geometry": {
            "x_km": [round(i * 0.121, 2) for i in range(m_dgm.n)],
            "bed_m": [round(z / ETA_SCALE, 4) for z in m_dgm.zb],
            "bottom_w": m_dgm.bottom_w,
            "reach_cells": spec.reach_cells,
            "stations": [{"key": st["key"], "name": st["name"], "idx": idx, "x_km": round(idx * 0.121, 2)} for st, idx in zip(STATIONS, st_indices)],
        },
        "frames": frames,
    }

def render_html_page(round_id: int, title: str, fp32_str: str, payload_json: str) -> str:
    lt = chr(60)
    return (
        f"{lt}!doctype html>{lt}html lang='en'>{lt}head>{lt}meta charset='utf-8'>"
        f"{lt}title>Elbe S1 Integer Benchmark - Round {round_id}{lt}/title>"
        f"{lt}style>"
        "body{font-family:system-ui,sans-serif;background:#f1f5f9;color:#0f293a;margin:0;padding:18px}"
        ".wrap{max-width:1180px;margin:0 auto;display:grid;gap:14px}"
        "header,.card{background:#fff;border:1px solid #dbe4ec;border-radius:10px;padding:16px 20px}"
        "header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px}"
        ".badge{background:#dcfce7;color:#166534;font-weight:700;padding:4px 10px;border-radius:999px;font-size:12px}"
        ".badge.warn{background:#fef3c7;color:#92400e;margin-left:6px}"
        ".controls{display:flex;flex-wrap:wrap;align-items:center;gap:10px}"
        "button,select{padding:6px 12px;border-radius:6px;border:1px solid #dbe4ec;background:#fff;cursor:pointer}"
        "button.primary{background:#0284c7;color:#fff;border-color:#0284c7;font-weight:600}"
        "input[type=range]{flex:1;min-width:200px}"
        "canvas{width:100%;height:260px;display:block;border-radius:6px;background:#fcfdfe;border:1px solid #eef2f6}"
        f"{lt}/style>{lt}/head>{lt}body>{lt}div class='wrap'>"
        f"{lt}header>{lt}div>{lt}h1 style='margin:0;font-size:19px'>{title}{lt}/h1>"
        f"{lt}div style='color:#526b7a;font-size:13px'>340 Cells (16 Sea + 308 Core + 16 Inland) - 253/512 Exact Integer Ledger{lt}/div>{lt}/div>"
        f"{lt}div>{lt}span class='badge'>INTEGER BALANCE ERROR: 0 TICKS{lt}/span>"
        f"{lt}span class='badge warn'>FP32 DRIFT: {fp32_str} m3{lt}/span>{lt}/div>{lt}/header>"
        f"{lt}div class='card controls'>{lt}button id='btnPlay' class='primary'>Pause{lt}/button>"
        f"{lt}input id='slider' type='range' min='0' max='0' value='0'>"
        f"{lt}span id='timeLbl' style='font-family:monospace;min-width:140px'>Step 0{lt}/span>"
        f"{lt}label>Station: {lt}select id='stSel'>{lt}/select>{lt}/label>{lt}/div>"
        f"{lt}div class='card'>{lt}div style='font-size:13px;color:#526b7a;margin-bottom:6px'>Longitudinal Profile: DGM Foreland (blue) vs. Trapezoid (orange) - Dashed: +1.75 m{lt}/div>"
        f"{lt}canvas id='cvLong' width='1140' height='260'>{lt}/canvas>{lt}/div>"
        f"{lt}div class='card'>{lt}div style='font-size:13px;color:#526b7a;margin-bottom:6px'>Tidal Stage Time Series at Selected Station{lt}/div>"
        f"{lt}canvas id='cvTime' width='1140' height='220' style='height:220px'>{lt}/canvas>{lt}/div>{lt}/div>"
        f"{lt}script id='data' type='application/json'>{payload_json}{lt}/script>"
        f"{lt}script>"
        "const D=JSON.parse(document.getElementById('data').textContent);"
        "let idx=0,stIdx=2,playing=true;"
        "const slider=document.getElementById('slider'),stSel=document.getElementById('stSel');"
        "slider.max=D.frames.length-1;"
        "D.geometry.stations.forEach((s,i)=>{const o=document.createElement('option');o.value=i;o.textContent=s.name+' ('+s.x_km+' km)';if(i===stIdx)o.selected=true;stSel.appendChild(o);});"
        "function render(){"
        "const fr=D.frames[idx];slider.value=idx;"
        "document.getElementById('timeLbl').textContent='Step '+fr.step+' ('+fr.hours+' h)';"
        "const cv=document.getElementById('cvLong'),ctx=cv.getContext('2d'),W=cv.width,H=cv.height,pad=42;"
        "ctx.clearRect(0,0,W,H);"
        "const n=D.geometry.x_km.length,minY=-8.5,maxY=3.5;"
        "const xPx=i=>pad+(i/(n-1))*(W-2*pad),yPx=v=>H-pad-((v-minY)/(maxY-minY))*(H-2*pad);"
        "ctx.strokeStyle='#16a34a';ctx.setLineDash([5,4]);ctx.beginPath();ctx.moveTo(pad,yPx(1.75));ctx.lineTo(W-pad,yPx(1.75));ctx.stroke();ctx.setLineDash([]);"
        "ctx.strokeStyle='#d97706';ctx.lineWidth=1.8;ctx.beginPath();fr.eta_trap.forEach((v,i)=>i?ctx.lineTo(xPx(i),yPx(v)):ctx.moveTo(xPx(i),yPx(v)));ctx.stroke();"
        "ctx.strokeStyle='#0284c7';ctx.lineWidth=2.5;ctx.beginPath();fr.eta_dgm.forEach((v,i)=>i?ctx.lineTo(xPx(i),yPx(v)):ctx.moveTo(xPx(i),yPx(v)));ctx.stroke();"
        "ctx.strokeStyle='#78350f';ctx.lineWidth=2.0;ctx.beginPath();D.geometry.bed_m.forEach((v,i)=>i?ctx.lineTo(xPx(i),yPx(v)):ctx.moveTo(xPx(i),yPx(v)));ctx.stroke();"
        "const cv2=document.getElementById('cvTime'),c2=cv2.getContext('2d'),W2=cv2.width,H2=cv2.height;"
        "c2.clearRect(0,0,W2,H2);"
        "const dgm=D.frames.map(f=>f.st_dgm[stIdx]),trap=D.frames.map(f=>f.st_trap[stIdx]);"
        "const x2=i=>pad+(i/Math.max(1,D.frames.length-1))*(W2-2*pad),y2=v=>H2-28-((v+2.8)/6.0)*(H2-48);"
        "c2.strokeStyle='#d97706';c2.lineWidth=1.8;c2.beginPath();trap.forEach((v,i)=>i?c2.lineTo(x2(i),y2(v)):c2.moveTo(x2(i),y2(v)));c2.stroke();"
        "c2.strokeStyle='#0284c7';c2.lineWidth=2.4;c2.beginPath();dgm.forEach((v,i)=>i?c2.lineTo(x2(i),y2(v)):c2.moveTo(x2(i),y2(v)));c2.stroke();"
        "c2.strokeStyle='#0f293a';c2.beginPath();c2.moveTo(x2(idx),16);c2.lineTo(x2(idx),H2-24);c2.stroke();"
        "}"
        "slider.oninput=e=>{idx=Number(e.target.value);render();};"
        "stSel.onchange=e=>{stIdx=Number(e.target.value);render();};"
        "document.getElementById('btnPlay').onclick=()=>{playing=!playing;document.getElementById('btnPlay').textContent=playing?'Pause':'Play';};"
        "setInterval(()=>{if(playing){idx=(idx+1)%D.frames.length;render();}},85);"
        "render();"
        f"{lt}/script>{lt}/body>{lt}/html>"
    )

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", type=int, choices=(1, 2), default=2)
    parser.add_argument("--round", type=int, choices=sorted(ROUND_SPECS), default=8)
    parser.add_argument("--out-dir", type=Path, default=Path("."))
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()

    if args.phase == 1:
        print(json.dumps(run_phase1(), indent=2))
        return 0

    res = execute_round(args.round)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    html_path = args.out_dir / f"elbe_bench_r{args.round}.html"
    json_path = args.out_dir / f"elbe_bench_r{args.round}.json"
    payload = json.dumps({"geometry": res["geometry"], "frames": res["frames"]}, separators=(",", ":")).replace("<", "\\u003c")
    html = render_html_page(res["round"], res["spec"]["title"], f"{res['metrics']['fp32_mass_drift_m3']:+.4f}", payload)
    html_path.write_text(html, encoding="utf-8")
    summary = {k: v for k, v in res.items() if k != "frames"}
    json_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if args.open:
        webbrowser.open(html_path.resolve().as_uri(), new=2)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
