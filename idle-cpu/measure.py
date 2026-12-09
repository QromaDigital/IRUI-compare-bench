#!/usr/bin/env python3
"""Measure the CPU a window uses while idle and under pointer motion.

Runs the same program built with IRUI, egui (eframe) and Iced, one at a time,
and reads each process's CPU time and context switches from /proc (Linux).

  cargo build --release
  xvfb-run -a -s "-screen 0 1280x800x24" python3 measure.py [--runs 3] [--idle 10] [--motion 5]

Scenarios:
  idle    nobody touches the window for --idle seconds
  motion  the pointer moves over empty space inside the window at 60 Hz
          for --motion seconds (needs xdotool)
CPU is reported as percent of one core; wakeups are voluntary context
switches per second, summed over the process's threads.
"""

import argparse
import glob
import json
import os
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APPS = [
    ("IRUI", "irui_app", "softbuffer (CPU) window"),
    ("egui", "egui_app", "eframe, glow (OpenGL)"),
    ("Iced", "iced_app", "tiny-skia (CPU) window"),
]


def sample(pid):
    with open(f"/proc/{pid}/stat") as f:
        fields = f.read().rsplit(")", 1)[1].split()
    cpu = (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")
    switches = 0
    for status in glob.glob(f"/proc/{pid}/task/*/status"):
        try:
            with open(status) as f:
                for line in f:
                    if line.startswith("voluntary_ctxt_switches"):
                        switches += int(line.split()[1])
        except FileNotFoundError:
            pass
    return cpu, switches, time.monotonic()


def rate(a, b):
    dt = b[2] - a[2]
    return 100 * (b[0] - a[0]) / dt, (b[1] - a[1]) / dt


def window_of(pid):
    out = subprocess.run(
        ["xdotool", "search", "--sync", "--onlyvisible", "--pid", str(pid)],
        capture_output=True, text=True, timeout=20,
    ).stdout.split()
    return out[-1] if out else None


def run_once(exe, idle_s, motion_s):
    env = dict(os.environ, WINIT_UNIX_BACKEND="x11")
    env.pop("WAYLAND_DISPLAY", None)
    p = subprocess.Popen([exe], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        win = window_of(p.pid)
        if win is None:
            raise RuntimeError(f"{exe}: no window")
        time.sleep(3)  # startup, first frames, font loading
        a = sample(p.pid)
        time.sleep(idle_s)
        idle = rate(a, sample(p.pid))

        a = sample(p.pid)
        n = int(motion_s * 60)
        for i in range(n):
            # Empty space right of the rows, inside the 900x700 window.
            x, y = 650 + (i % 120), 300 + (i % 40)
            subprocess.run(["xdotool", "mousemove", "--window", win, str(x), str(y)], check=True)
            time.sleep(max(0.0, 1 / 60 - 0.002))
        motion = rate(a, sample(p.pid))
        if p.poll() is not None:
            raise RuntimeError(f"{exe} exited early")
        return idle, motion
    finally:
        p.kill()
        p.wait()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--idle", type=float, default=10)
    ap.add_argument("--motion", type=float, default=5)
    ap.add_argument("--json", help="also write results to this file")
    args = ap.parse_args()
    target = os.path.join(HERE, "target", "release")
    results = []
    for name, binary, how in APPS:
        runs = [run_once(os.path.join(target, binary), args.idle, args.motion) for _ in range(args.runs)]
        med = lambda xs: statistics.median(xs)
        r = {
            "framework": name,
            "presentation": how,
            "idle_cpu_pct": med([x[0][0] for x in runs]),
            "idle_wakeups_per_s": med([x[0][1] for x in runs]),
            "motion_cpu_pct": med([x[1][0] for x in runs]),
            "motion_wakeups_per_s": med([x[1][1] for x in runs]),
            "runs": args.runs,
        }
        results.append(r)
        print(json.dumps(r), file=sys.stderr)
    print(f"\nidle {args.idle:g} s and pointer motion {args.motion:g} s at 60 Hz; median of {args.runs} runs; CPU in % of one core\n")
    print("| Framework | Window | Idle CPU | Idle wakeups/s | Pointer-motion CPU | Pointer-motion wakeups/s |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    for r in results:
        print(
            f"| {r['framework']} | {r['presentation']} | {r['idle_cpu_pct']:.2f}% | {r['idle_wakeups_per_s']:.1f} "
            f"| {r['motion_cpu_pct']:.1f}% | {r['motion_wakeups_per_s']:.0f} |"
        )
    if args.json:
        with open(args.json, "w") as f:
            json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()
