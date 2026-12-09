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

Each harness is its own Cargo project with its own lockfile. All four depend
on IRUI at a pinned commit; update the `rev` in each `Cargo.toml` (and run
`cargo update -p irui`) to benchmark a newer IRUI.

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
| Iced: diff, layout, draw and tiny-skia paint of the whole window | 38,120 |
| Slint: software render to a buffer | 142 |

These rows do different amounts of work, so compare them with care. The
like-for-like pairs are IRUI's whole-window repaint against Iced's whole
frame (both paint every pixel on the CPU), and IRUI's damage-tracked frame
against egui's (neither rasterizes the full window). Iced's whole-frame
number is far above the others and we have not profiled why; treat it as
this harness's measurement, not a verdict on Iced.

## Patched dependencies

The `vendor/` and `gpui-list/vendor/` directories hold small compatibility
patches of `cosmic-text`, `image`, `markup5ever`, `string_cache` and
`gpui-pre-wgpu` so the older framework versions build against current
dependencies. Each is applied only through that harness's `[patch.crates-io]`
section. Remove a patch once a compatible release is available upstream.

## License

MIT OR Apache-2.0, matching IRUI. Vendored crates keep their own licenses.
