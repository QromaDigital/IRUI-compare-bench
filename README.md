# IRUI comparison benchmarks

Standalone harnesses that measure [IRUI](https://github.com/QromaDigital/IRUI-ImmediateRenderingUserInterface)
against other Rust UI frameworks on the same machine. They live outside the
library repository so their dependency graphs and the patched third-party
crates they need never touch IRUI's own build.

| Harness | Compares | Run |
| --- | --- | --- |
| [Root crate](src/main.rs) | IRUI, egui, Iced and Slint frame cost for one 60-row program | `cargo run --release --locked` |
| [fastframe-list](fastframe-list/README.md) | IRUI and Fastframe fixed-height virtual list preparation | `cargo run --release --locked --manifest-path fastframe-list/Cargo.toml` |
| [gpui-list](gpui-list/README.md) | IRUI, GPUI and egui scrolling list preparation | `cargo run --release --locked --manifest-path gpui-list/Cargo.toml` |
| [idle-cpu](idle-cpu/README.md) | IRUI, egui and Iced CPU use in real windows, idle and under pointer motion | `xvfb-run -a python3 idle-cpu/measure.py` (after `cargo build --release --locked --manifest-path idle-cpu/Cargo.toml`) |
| [idle-windows](idle-windows/README.md) | IRUI and Slint CPU use in real Windows windows, idle, ticking and under pointer motion | `python idle-windows/measure.py` (after `cargo build --release --locked --manifest-path idle-windows/Cargo.toml`) |

Each harness is its own Cargo project with its own lockfile. All harnesses
except `idle-windows` (`0.2.3`) depend on published `irui = "0.2.0"` from crates.io (with
`default-features = false` plus only the features each harness needs). See the
[IRUI benchmark methodology and published results](https://github.com/QromaDigital/IRUI-ImmediateRenderingUserInterface/blob/main/docs/benchmarks/README.md)
for the 0.2.0 numbers and raw trial tables. `gpui-list` and
`gpui-list/official` require Rust 1.100 or newer (edition 2024).

## Frame time (root crate)

Same machine and date as the [idle-cpu](idle-cpu/README.md) results (4-core
Xeon @ 2.30 GHz, Linux, no GPU, Rust 1.97), IRUI at `bc1256a`, median of
3 runs of `cargo run --release --locked`. Each frame the tick label changes.

| Framework: what one frame does | µs/frame |
| --- | ---: |
| IRUI: view, layout, diff, CPU paint of the changed label only | 38 |
| IRUI: same, but the whole 900 × 700 window repainted | 437 |
| IRUI: woken with nothing changed (view + hash, then skipped) | 13 |
| egui: layout, shapes, tessellation (no rasterization) | 175 |
| Iced: view-tree build only (lower bound) | 12 |
| Slint: software render to a buffer | 142 |

These rows do different amounts of work. In particular, egui excludes
rasterization. The original Iced full-window result (38,120 µs) is invalid:
the harness kept recording onto the previous frame's draw list.

### Iced forced full repaint: corrected rerun

The corrected harness resets recording before each widget draw, as Iced's
[runtime does](https://github.com/iced-rs/iced/blob/0.14.0/runtime/src/user_interface.rs#L482-L494).
The test checks every pixel and the quad/text counts for all 100 benchmark
ticks against a fresh renderer of the same tick. Only the full-frame Iced
path changed; the real-window harness is separate.

| Same-machine rerun | µs/frame (median) |
| --- | ---: |
| Iced, before correcting the draw-list accumulation (invalid) | 36,206.5 |
| Iced, forced full-viewport tiny-skia repaint after the correction | 707.2 |
| IRUI, forced full-viewport repaint in the corrected run | 303.1 |

Debian 13, AMD EPYC 9V74, Rust 1.100.1, release with the same lockfile and
CPU affinity. Five fresh processes per version, alternating order. The
Iced row uses 10 warmup frames and the median of three 30-frame means in
each process. The forced repaint does not represent Iced's native
window compositor, which can track damage; neither row measures
window presentation, and the frameworks use different widget styles.

## Patched dependencies

The `vendor/` and `gpui-list/vendor/` directories hold small compatibility
patches of `cosmic-text`, `image`, `markup5ever`, `string_cache` and
`gpui-pre-wgpu` so the older framework versions build against current
dependencies. Each is applied only through that harness's `[patch.crates-io]`
section. Remove a patch once a compatible release is available upstream.

## License

MIT OR Apache-2.0, matching IRUI. Vendored crates keep their own licenses.
