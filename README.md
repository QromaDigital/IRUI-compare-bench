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

Each harness is its own Cargo project with its own lockfile. All three depend
on IRUI at a pinned commit; update the `rev` in each `Cargo.toml` (and run
`cargo update -p irui`) to benchmark a newer IRUI.

## Patched dependencies

The `vendor/` and `gpui-list/vendor/` directories hold small compatibility
patches of `cosmic-text`, `image`, `markup5ever`, `string_cache` and
`gpui-pre-wgpu` so the older framework versions build against current
dependencies. Each is applied only through that harness's `[patch.crates-io]`
section. Remove a patch once a compatible release is available upstream.

## License

MIT OR Apache-2.0, matching IRUI. Vendored crates keep their own licenses.
