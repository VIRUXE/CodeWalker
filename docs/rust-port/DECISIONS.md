# Decisions

A running log of the non-obvious choices made during the port, newest last.

## 1. `native-windows-gui` for the UI

WinForms is a managed layer over Win32 common controls. `native-windows-gui`
(nwg) is the Rust equivalent: it creates the same real Win32 windows and
common controls, so the UI keeps its native look, keyboard navigation,
themes and DPI behaviour. A pure-Rust toolkit (egui, iced) would render its
own widgets and change the UI, which the port must not do; hand-rolling a
WinForms-shaped layer over raw Win32 would be a wrapper the project does not
want to own. nwg's `ExternCanvas` gives a bare child HWND for the Direct3D
swap chain, and its derive macro keeps each form close in shape to the
original `InitializeComponent`.

Verified by cross-compiling nwg 1.0.13 + native-windows-derive 1.0.5 for
`x86_64-pc-windows-msvc`, exercising Window, Button, TreeView, ListView,
TabsContainer, TextInput, NumberSelect, TrackBar, ComboBox, CheckBox,
StatusBar, Font, FileDialog, message boxes and ExternCanvas.

## 2. `x86_64-pc-windows-msvc` as the default target

Set in `.cargo/config.toml` so every `cargo` invocation targets Windows.
This lets the port be type-checked on non-Windows hosts with
`cargo check` while binaries are produced on Windows. The GNU target is not
supported: Direct3D and the common controls manifest expect the MSVC ABI.

## 3. Verification without a runtime

No GTA V installation or Windows GPU is available during the port. Each
ported file is verified by (a) `cargo check` for the Windows target and
(b) a review pass that compares the Rust against the C# line by line for
fidelity. Runtime behaviour is expected to match because the code is a
direct translation; any deviation found at runtime is a bug to be fixed
against the C# reference.

## 4. C# source stays in the repository

The original projects are kept untouched as the reference. This keeps
`git blame` and side-by-side review simple and lets the fork track
upstream `master` for future re-syncs.

## 5. Precompiled shaders are shared, not ported

The app loads `Shaders/*.cso` at runtime. The Rust build reads the very
same files, so the HLSL project needs no translation and the shader
binaries are guaranteed identical.

## 6. Third-party WinForms libraries are reimplemented

DockPanelSuite, FastColoredTextBox and STNodeEditor are custom-drawn
controls with no native equivalent. They are ported as separate crates
(`dockpanel`, `fctb`, and STNodeEditor inside `codewalker-winforms`) so the
Project window, Explorer, text editors and node editor look and behave the
same. Only the parts CodeWalker uses are ported.

## 7. `glam` for math, with a conversion rule

The port uses `glam`, the standard Rust math crate, rather than
reimplementing SharpDX.Mathematics. glam is column-major with column
vectors while SharpDX is row-major with row vectors, so matrix and
quaternion products swap operand order and `M11..M44` element access swaps
indices. Because a flipped product still compiles and still yields a matrix,
and there is no runtime test environment, PORTING-GUIDE.md rule 12 requires
every ported line containing a matrix or quaternion product to carry a
comment quoting the original C# expression.

`cw-math` re-exports glam and adds what glam lacks and CodeWalker uses:
`BoundingBox`, `BoundingSphere`, `Ray`, `Plane`, `Vector2I`, `Half` and the
.NET-compatible float formatting helpers.

## 8. Real crates instead of .NET shims

`flate2` for deflate, `aes` and `sha1` for the RPF crypto and key hashes,
`quick-xml` behind a small DOM for the meta XML, `indexmap` where the C#
relies on `Dictionary` enumeration order. No layer imitating the BCL is
built.

## 9. `cw-controls` for what nwg does not provide

nwg has no tool strip, property grid, split container, checked list box,
group box, virtual-mode list view or chart, and CodeWalker uses all of them.
They are implemented once in `cw-controls` as real Win32 controls created
through nwg's `ControlBase` and driven with `bind_raw_event_handler`, so
they compose with the rest of the nwg form.

## 10. nwg (winapi 0.3) and the `windows` crate side by side

nwg is built on `winapi` 0.3; the renderer, input and audio use `windows`
0.62. Both are kept, and they meet only at raw handles: nwg's
`ControlHandle::Hwnd(h)` is rebuilt as `windows::Win32::Foundation::HWND`.
No other type crosses the boundary.

## 11. `windows` crate gotchas found while probing

- Glob-importing `windows::Win32::Graphics::GdiPlus` shadows `Result::Ok`
  with a `Status` constant. Import GdiPlus items explicitly.
- The common-controls flag is `ICC_UPDOWN_CLASS`, not `ICC_UPDOWN_CLASSES`.
- `CreateWindowExW` returns `Result<HWND>`; parent and instance are
  `Option<_>`. `SendMessageW` takes `Option<WPARAM>` / `Option<LPARAM>`.
- In nwd's `#[nwg_control(...)]`, builder setters that take `Option<_>`
  (such as `ExternCanvas::parent`) need `parent: Some(&data.window)`.

## Known upstream behaviour preserved

(none recorded yet)
