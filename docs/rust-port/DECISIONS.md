# Decisions

A running log of the non-obvious choices made during the port, newest last.

## 1. Native Win32 through the `windows` crate, no GUI framework

WinForms is a managed wrapper over Win32 common controls. Building the port
on the same controls is the only way to keep the UI pixel-identical and
behaviourally identical (keyboard navigation, accessibility, themes, DPI).
GUI toolkits such as egui, iced or gtk would change the look and the
behaviour. The `windows` crate gives complete, typed bindings for Win32,
GDI, Direct3D 11, DXGI, XInput, XAudio2 and WIC, so no other binding layer
is needed.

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

## Known upstream behaviour preserved

(none recorded yet)
