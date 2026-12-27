#!/usr/bin/env python3
"""Measure what an open window costs on Windows: CPU, GPU load and graphics-card power.

  cargo build --release --locked
  python measure.py [--runs 3] [--seconds 8] [--json results-windows.json]

Scenarios, each in a fresh process, 3 s after it opened its window:
  idle    nothing happens
  tick    one label changes ten times a second
  motion  60 pointer-move messages a second over empty space, posted to the window; the real pointer stays put

cpu_ms_per_s comes from the process's cycle counter, which is exact where Windows' CPU times move in 15.6 ms steps.
Card power is the whole NVIDIA card, so the desktop is part of it; "no window" is the same without any of these apps.
"""
import argparse, ctypes, json, os, pathlib, random, statistics, subprocess, threading, time
from ctypes import wintypes as w

HERE = pathlib.Path(__file__).resolve().parent / "target" / "release"
K, U = ctypes.WinDLL("kernel32"), ctypes.WinDLL("user32")
APPS = {
    "IRUI, CPU (softbuffer)": (["irui_app.exe", "cpu"], {}),
    "Slint, CPU (software)": (["slint_app.exe"], {"SLINT_BACKEND": "winit-software"}),
    "IRUI, GPU (wgpu)": (["irui_app.exe", "gpu"], {}),
    "Slint, GPU (FemtoVG, OpenGL)": (["slint_app.exe"], {"SLINT_BACKEND": "winit-femtovg"}),
}


def cycles(handle):
    n = ctypes.c_uint64(); K.QueryProcessCycleTime(w.HANDLE(handle), ctypes.byref(n)); return n.value


def cycle_rate():
    """Cycles a second as Windows counts them, from this process keeping one core busy."""
    me = K.GetCurrentProcess; me.restype = w.HANDLE
    a, t = cycles(me()), time.perf_counter()
    while time.perf_counter() - t < 0.5: pass
    return (cycles(me()) - a) / (time.perf_counter() - t)


def window(pid):
    found = []
    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def each(h, _):
        p = w.DWORD(); U.GetWindowThreadProcessId(h, ctypes.byref(p))
        title = ctypes.create_unicode_buffer(64); U.GetWindowTextW(w.HWND(h), title, 64)
        if p.value == pid and U.IsWindowVisible(h) and title.value == "idle-bench": found.append(h)  # winit also owns a helper window
        return True
    end = time.time() + 15
    while time.time() < end:
        U.EnumWindows(each, 0)
        if found: return found[0]
        time.sleep(0.1)
    raise SystemExit("no window")


class Card(threading.Thread):
    def __init__(self, seconds):
        super().__init__(); self.seconds, self.rows = seconds, []
    def run(self):
        p = subprocess.Popen(["nvidia-smi", "--query-gpu=power.draw,utilization.gpu", "--format=csv,noheader,nounits", "-lms", "200"], stdout=subprocess.PIPE, text=True)
        threading.Timer(self.seconds, p.kill).start()
        for line in p.stdout:
            try: self.rows.append([float(x) for x in line.split(",")])
            except ValueError: pass


def once(app, scene, seconds, rate):
    if app:
        cmd, env = APPS[app]
        p = subprocess.Popen([str(HERE / cmd[0]), *(["tick"] if scene == "tick" else []), *cmd[1:]], env={**os.environ, **env}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        h = window(p.pid)
    time.sleep(3)
    try:
        card = Card(seconds); card.start()
        a, t = cycles(int(p._handle)) if app else 0, time.perf_counter(); i = 0
        while (now := time.perf_counter() - t) < seconds:
            if scene == "motion" and app:
                U.PostMessageW(w.HWND(h), 0x0200, 0, (300 + i % 40) << 16 | 650 + i % 120); i += 1
                time.sleep(max(0, i / 60 - now))
            else: time.sleep(min(0.1, seconds - now))
        spent = (cycles(int(p._handle)) - a) / rate / (time.perf_counter() - t) * 1000 if app else 0
        card.join()
        if app and p.poll() is not None: raise SystemExit(f"{app} exited early")
        return spent, *(statistics.fmean(c) for c in zip(*card.rows))
    finally:
        if app: p.kill(); p.wait()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", type=int, default=3); ap.add_argument("--seconds", type=float, default=8); ap.add_argument("--json")
    o = ap.parse_args(); rate = cycle_rate(); runs = {}
    jobs = [(a, s) for a in APPS for s in ("idle", "tick", "motion")] + [(None, "idle")]
    for _ in range(o.runs):
        random.shuffle(jobs)
        for j in jobs: runs.setdefault(j, []).append(once(*j, o.seconds, rate))
    rows = [{"app": a or "no window", "scene": s, **{k: round(statistics.median(c), 3) for k, c in zip(("cpu_ms_per_s", "card_watts", "card_load_pct"), zip(*r))}, "runs": [[round(x, 3) for x in t] for t in r]} for (a, s), r in sorted(runs.items(), key=lambda x: (list(APPS).index(x[0][0]) if x[0][0] else 9, ["idle", "tick", "motion"].index(x[0][1])))]
    print("| App | Scene | CPU, ms per second | Card power, W | Card load |\n| --- | --- | ---: | ---: | ---: |")
    for r in rows: print(f"| {r['app']} | {r['scene']} | {r['cpu_ms_per_s']:.2f} | {r['card_watts']:.1f} | {r['card_load_pct']:.0f}% |")
    if o.json: pathlib.Path(o.json).write_text(json.dumps({"seconds": o.seconds, "results": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
