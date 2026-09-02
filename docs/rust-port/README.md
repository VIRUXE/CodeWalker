# CodeWalker Rust port

This fork carries a Rust port of CodeWalker alongside the original C# source.
The C# projects stay in the tree as the reference implementation; the Rust
workspace lives under `rust/` and is built from the repository root.

## Goals and constraints

- **1:1 port.** Every C# source file has a Rust counterpart with the same
  structure, names (adapted to Rust casing), behaviour and comments. No
  redesign, no feature changes, no "improvements" that alter behaviour.
- **Windows only.** The app targets `x86_64-pc-windows-msvc`. Win32, GDI,
  Direct3D 11, DXGI, XInput and XAudio2 are used directly through the
  `windows` crate. Nothing is abstracted for other platforms.
- **UI unchanged.** WinForms is a thin wrapper over Win32 common controls.
  The port recreates each form with the same native controls, at the same
  pixel positions and sizes, with the same menus, tab order and behaviour.
  Custom-drawn third-party controls (DockPanelSuite, FastColoredTextBox,
  STNodeEditor, PropertyGrid) are reimplemented to look and act the same.
- **No test environment.** There is no machine with GTA V or a Windows GPU
  attached to this work. Verification is `cargo check` against the Windows
  target plus line-by-line review against the C# source. Runtime testing
  is done by whoever runs the binaries.

## Layout

```
Cargo.toml                 workspace root
.cargo/config.toml         default target = x86_64-pc-windows-msvc
rust/
  sharpdx-math/            SharpDX.Mathematics types (Vector3, Matrix, Quaternion, ...)
  winforms/                System.Windows.Forms / System.Drawing subset on Win32 + GDI
  dockpanel/               WeifenLuo DockPanelSuite (VS2015 theme)
  fctb/                    FastColoredTextBox
  codewalker-core/         CodeWalker.Core
  codewalker-winforms/     CodeWalker.WinForms (custom controls, STNodeEditor)
  codewalker/              CodeWalker (main app; lib + bin)
  codewalker-modmanager/   CodeWalker.ModManager
  codewalker-errorreport/  CodeWalker.ErrorReport
  codewalker-peds/         CodeWalker.Peds launcher
  codewalker-vehicles/     CodeWalker.Vehicles launcher
  codewalker-rpfexplorer/  CodeWalker.RPFExplorer launcher
  codewalker-gen9converter/CodeWalker.Gen9Converter launcher
  tools/                   maintenance scripts (port status report)
docs/rust-port/            this documentation
Shaders/                   precompiled HLSL (.cso), loaded at runtime, unchanged
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for how the crates map onto the C#
projects and what replaces each .NET / NuGet dependency,
[PORTING-GUIDE.md](PORTING-GUIDE.md) for the translation rules every ported
file follows, [DECISIONS.md](DECISIONS.md) for the reasoning behind the
larger choices, and [STATUS.md](STATUS.md) for per-file progress.

## Building

On Windows with the MSVC build tools and a stable Rust toolchain:

```
cargo build --release
```

Binaries land in `target/x86_64-pc-windows-msvc/release/`. The `Shaders/`
directory must sit next to the executables, exactly as with the C# build.

On Linux or macOS only type-checking is possible:

```
rustup target add x86_64-pc-windows-msvc
cargo check --workspace
```

## Port status

`python3 rust/tools/port_status.py` regenerates [STATUS.md](STATUS.md) by
scanning the Rust sources for `// Ported from:` headers and comparing them
with the list of C# files. Run it before committing a batch of ported files.
