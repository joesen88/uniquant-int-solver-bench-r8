#!/usr/bin/env python3
"""1-Klick-Demo: Selbsttest, FP64-vs-Int-Benchmark und Offline-Viewer."""
import subprocess
import sys
import webbrowser
from pathlib import Path

root = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(root / "elbe_bench_r8.py"), "--phase", "1"], check=True)
subprocess.run([sys.executable, str(root / "bench_fp64_vs_int.py")], check=True)
subprocess.run([sys.executable, str(root / "elbe_bench_r8.py"), "--round", "8"], check=True)

webbrowser.open((root / "elbe_vision_erklaerung.html").as_uri(), new=2)
webbrowser.open((root / "elbe_bench_r8.html").as_uri(), new=2)
