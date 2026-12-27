# idle-windows

What an open window costs on Windows when nobody touches it, for the same 60-row
program in IRUI 0.2.3 and Slint 1.19.1. Both open a 900 × 700 window, draw real
fonts and have accessibility on.

```sh
cargo +stable-x86_64-pc-windows-msvc build --release --locked
python measure.py --runs 3 --seconds 5 --json results-windows.json
python threads.py
```

Ryzen 5 2600, GTX 1070, Windows 11, 27 December 2026. Median of three fresh
processes in random order; CPU in milliseconds per second of one core, so 10 is 1%.

| Window | Untouched | One label changing 10×/s | Pointer moving, 60 messages/s |
| --- | ---: | ---: | ---: |
| IRUI, CPU (softbuffer) | 0.00 | 3.9 | 18.7 |
| Slint, CPU (software) | 0.00 | 7.8 | 22.1 |
| IRUI, GPU (wgpu) | 3.2 | 23.1 | 19.2 |
| Slint, GPU (FemtoVG, OpenGL) | 0.00 | 23.9 | 20.5 |

- **Untouched:** three of the four use no measurable CPU. IRUI's GPU window uses
  about 0.3% of a core, and none of it is IRUI's own thread. `threads.py` puts it
  in NVIDIA's Vulkan and Direct3D 12 driver threads, which wgpu loads side by side
  ([output](threads-windows.txt)). Other drivers may behave
  differently. Slint read 0.00 in all three runs, and 0.5 in the separate thread check.
- **Changing label:** IRUI's CPU window used half of what Slint's did. The GPU
  windows are level.
- **Pointer:** level, given the spread. One IRUI CPU run took 45 ms against 18 and
  19 in the other two. Every number is in [the raw results](results-windows.json).

## What this does not show

**Battery life.** This is a desktop with no battery. The only power reading is for
the whole graphics card, and it sat at 39–40 W in every row, so it separates
nothing. With no test window open it was higher (43.5 W), because whatever the
windows had been covering was drawing.

The buttons and spacing differ between the two, so fewer rows fit in IRUI's window.
Pointer moves are posted to the window; the real pointer stays still.
