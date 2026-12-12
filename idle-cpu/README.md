# Idle CPU: IRUI, egui and Iced in real windows

The same program (a title and 60 rows of label, button, label in a 900 × 700
window) built three times:

| Binary | Framework | Window and renderer |
| --- | --- | --- |
| [`irui_app`](src/bin/irui_app.rs) | IRUI (main at `bc1256a`) | winit + softbuffer, CPU rasterizer |
| [`egui_app`](src/bin/egui_app.rs) | egui / eframe 0.38 | winit + glow (OpenGL), default reactive mode |
| [`iced_app`](src/bin/iced_app.rs) | Iced 0.14 | winit + softbuffer, tiny-skia |

[`measure.py`](measure.py) starts each one, waits 3 s, then reads the
process's CPU time and voluntary context switches (all threads) from `/proc`:

- **idle**: nobody touches the window for 10 s;
- **pointer motion**: the default run sends 300 `xdotool` moves over empty space
  inside the window. The target is 60 moves/s for 5 s, but process launch and
  scheduling affect the actual rate and duration. Nothing in any app changes.

```sh
cargo build --release --locked
xvfb-run -a -s "-screen 0 1280x800x24" python3 measure.py --runs 3
```

Needs Linux, X11 (or Xvfb) and `xdotool`.

## Results

Linux, Xvfb, 4-core Intel Xeon @ 2.30 GHz cloud VM, no GPU (egui's OpenGL runs
on Mesa 25.2 llvmpipe), Rust 1.97, 2026-12-09. Median of 3 runs. CPU is percent
of one core. The harness divides by measured elapsed time; the saved results
report CPU and context-switch rates, not the achieved pointer cadence.
Raw numbers: [`results-linux-xvfb.json`](results-linux-xvfb.json).

| Framework | Idle CPU | Idle wakeups/s | Pointer-motion CPU | Pointer-motion wakeups/s |
| --- | ---: | ---: | ---: | ---: |
| IRUI | 0.00% | 0 | 0.5% | 55 |
| egui (eframe) | 0.00% | 0 | 151% | 4,830 |
| Iced | 0.00% | 0 | 0.7% | 53 |

What this shows, and what it doesn't:

- **All three are at zero when idle.** None of them runs a frame loop while
  nothing happens, so IRUI has no idle advantage over egui or Iced here.
- **Under pointer motion that changes nothing**, IRUI and Iced stay under
  1% of a core: IRUI runs the view, sees an identical tree and skips layout
  and paint; Iced does not redraw. eframe repaints the whole window for every
  input event by design.
- **egui's 151% is mostly software OpenGL.** With no GPU, Mesa's llvmpipe
  rasterizes every egui repaint on the CPU across several threads (hence
  the context switches). On a machine with a GPU, egui's motion cost would be
  far lower. What carries over is that egui repaints on every pointer move
  and IRUI does not.
- IRUI and Iced both present through softbuffer, so their columns compare
  like for like; egui's does not.
