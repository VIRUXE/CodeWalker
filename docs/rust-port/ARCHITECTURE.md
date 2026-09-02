# Architecture

## Project to crate map

| C# project                  | Kind    | Rust crate                 | Notes |
|-----------------------------|---------|----------------------------|-------|
| CodeWalker.Core             | library | `codewalker-core`          | Game file formats, RPF, meta/PSO, resources, world data. No UI. |
| CodeWalker.WinForms         | library | `codewalker-winforms`      | The project's own controls: TextBoxFix, TreeViewFix, PropertyGridFix, QuaternionBox, FormUtils, STNodeEditor. |
| CodeWalker                  | exe     | `codewalker` (lib + bin)   | Forms, Project window, Direct3D 11 renderer, tools. Library so launchers can reuse forms. |
| CodeWalker.ModManager       | exe     | `codewalker-modmanager`    | |
| CodeWalker.ErrorReport      | exe     | `codewalker-errorreport`   | |
| CodeWalker.Peds             | exe     | `codewalker-peds`          | Launcher: runs `PedsForm` from `codewalker`. |
| CodeWalker.Vehicles         | exe     | `codewalker-vehicles`      | Launcher: runs `VehicleForm`. |
| CodeWalker.RPFExplorer      | exe     | `codewalker-rpfexplorer`   | Launcher: runs `ExploreForm`. |
| CodeWalker.Gen9Converter    | exe     | `codewalker-gen9converter` | Launcher: runs `ConvertAssetsForm`. |
| CodeWalker.Shaders          | HLSL    | (none)                     | Precompiled `.cso` files in `Shaders/` are loaded at runtime, as in C#. |

Support crates that have no C# counterpart:

| Crate          | Purpose |
|----------------|---------|
| `cw-math`      | Re-exports `glam` and adds the shapes and helpers CodeWalker needs that glam lacks: `BoundingBox`, `BoundingSphere`, `Ray`, `Plane`, `Vector2I`, `Half`, `FloatUtil` and the .NET-compatible float formatting. |
| `cw-controls`  | The controls WinForms provides but `native-windows-gui` does not: tool strips, property grid, split container, checked list box, group box, virtual-mode list view, chart. Built as real Win32 controls on top of nwg's `ControlBase`. |
| `dockpanel`    | DockPanelSuite (VS2015 theme) reimplemented on nwg. |
| `fctb`         | FastColoredTextBox reimplemented on nwg. |

## Framework and NuGet replacements

The port uses real Rust crates. It does not recreate .NET or SharpDX APIs in Rust.

| .NET / NuGet dependency            | Used by            | Rust replacement |
|------------------------------------|--------------------|------------------|
| System.Windows.Forms               | App, WinForms      | `native-windows-gui` (`nwg`) + `native-windows-derive` (`nwd`). Real Win32 windows and common controls, so the UI is unchanged. |
| System.Drawing                     | App, WinForms      | nwg's `Bitmap`/`Icon`/`Font`/`ImageList` plus `windows` GDI calls where a control draws itself. |
| SharpDX.Mathematics                | Core, App, WinForms| `glam`, re-exported through `cw-math`. **glam is column-major with column vectors; SharpDX is row-major with row vectors.** See rule 12 in PORTING-GUIDE.md. |
| SharpDX.Direct3D11 / DXGI          | App renderer       | `windows` crate `Win32::Graphics::Direct3D11` / `Dxgi`, called directly. |
| SharpDX.D3DCompiler                | App (FXC tools)    | `windows` crate `Win32::Graphics::Direct3D::Fxc`. |
| SharpDX.XInput                     | App input          | `windows` crate `Win32::UI::Input::XboxController`. |
| SharpDX.XAudio2                    | App audio          | `windows` crate `Win32::Media::Audio::XAudio2`. |
| SharpDX.WIC                        | App texture export | `windows` crate `Win32::Graphics::Imaging`. |
| DockPanelSuite (WeifenLuo)         | Project, Explorer  | `dockpanel` crate. |
| FastColoredTextBox (FCTB)          | Text/XML/Meta forms| `fctb` crate. |
| System.Xml (XmlDocument DOM)       | Core meta XML      | `quick-xml`, with a small DOM built on it in `codewalker-core::utils::xml` (CodeWalker uses `SelectSingleNode`/`SelectNodes`-style access). |
| System.IO.Compression (Deflate)    | Core RPF           | `flate2`. |
| System.Security.Cryptography       | Core RPF, keys     | `aes` (AES-256 ECB, no padding), `sha1`. |
| Dictionary with insertion order    | Core World/Weather | `indexmap` where the C# relies on enumeration order. |
| System.Threading / Tasks           | Core, App          | `std::thread`, `std::sync`, channels. Same threads, same lock scopes. |

## The `windows` crate feature set

Verified to cross-compile for `x86_64-pc-windows-msvc`:

```
Win32_Foundation, Win32_System_LibraryLoader, Win32_System_Com, Win32_System_Threading,
Win32_UI_WindowsAndMessaging, Win32_UI_Controls, Win32_UI_Controls_Dialogs,
Win32_UI_Input_KeyboardAndMouse, Win32_UI_Shell, Win32_UI_Shell_Common, Win32_UI_HiDpi,
Win32_Graphics_Gdi, Win32_Graphics_GdiPlus, Win32_Graphics_Dwm,
Win32_Graphics_Direct3D, Win32_Graphics_Direct3D11, Win32_Graphics_Direct3D_Fxc,
Win32_Graphics_Dxgi, Win32_Graphics_Dxgi_Common,
Win32_Graphics_Imaging, Win32_Graphics_Imaging_D2D,
Win32_Media_Audio, Win32_Media_Audio_XAudio2, Win32_UI_Input_XboxController,
Win32_System_DataExchange, Win32_System_Ole, Win32_System_Registry,
Win32_System_SystemInformation, Win32_System_Memory, Win32_System_Performance,
Win32_Storage_FileSystem, Win32_System_Diagnostics_Debug
```

nwg is built on `winapi` 0.3 while the renderer uses `windows` 0.62. The two meet only
at raw handles: take nwg's `ControlHandle::Hwnd(h)` and rebuild it as
`windows::Win32::Foundation::HWND(h as *mut _)`. No other type crosses the boundary.

## Control coverage

nwg provides, and the port uses directly: `Window`, `Button`, `CheckBox`, `RadioButton`,
`Label`, `TextInput`, `TextBox`, `RichTextBox`, `ComboBox`, `ListBox`, `ListView`,
`TreeView`, `TabsContainer`/`Tab`, `TrackBar`, `NumberSelect` (NumericUpDown),
`ProgressBar`, `ScrollBar`, `StatusBar`, `Menu`/`MenuItem`/`MenuSeparator`, `Frame`
(Panel), `ImageFrame` (PictureBox), `Tooltip`, `Timer`, `FileDialog` (open/save/folder),
`ImageList`, `Font`, `Icon`, `Bitmap`, `Clipboard`, `Cursor`, and `ExternCanvas`.

`ExternCanvas` is the render surface: it owns a plain child HWND with no background
erase, which is what the Direct3D 11 swap chain is bound to.

`cw-controls` fills the gaps, each as a real Win32 control created through nwg's
`ControlBase` and driven with `bind_raw_event_handler`:

| Missing from nwg | Win32 basis | Used by |
|---|---|---|
| `ToolStrip`, `ToolStripButton`, `ToolStripSplitButton`, `ToolStripSeparator`, `ToolStripSpringTextBox`, `ToolStripStatusLabel` | `ToolbarWindow32`, owner-drawn | WorldForm, ExploreForm, ProjectForm, viewers |
| `PropertyGrid` (+ read-only variant) | custom-drawn window | selection info, project panels, viewers |
| `SplitContainer` | custom-drawn splitter + two `Frame`s | 20 forms |
| `CheckedListBox` | `ListBox` with `LBS_OWNERDRAWFIXED`, or `SysListView32` with checkboxes | project panels |
| `GroupBox` | `BUTTON` with `BS_GROUPBOX` | 23 uses |
| virtual-mode `ListView` | `LVS_OWNERDATA` + `LVN_GETDISPINFO` | ExploreForm, BrowseForm |
| `Chart` | custom-drawn | statistics/utilisation displays |

## Dependency direction

```
glam  <-  cw-math  <-  codewalker-core  <-  codewalker  <-  launchers
nwg   <-  cw-controls  <-  codewalker-winforms, dockpanel, fctb  <-  codewalker
windows  <-  codewalker (renderer, input, audio)
```

`codewalker-core` never depends on nwg, `windows` or Direct3D, exactly like the
`netstandard2.0` C# project.

## Threading model

CodeWalker uses a UI thread (the nwg message loop) plus worker threads for game file
loading (`GameFileCache`), rendering (`WorldForm` render loop) and background tasks.
The port keeps the same thread boundaries. `Control.Invoke` / `BeginInvoke` become
`nwg::Notice`: each form owns a `Notice` per marshalling site, workers push the payload
into a `Mutex<VecDeque<_>>` and call `NoticeSender::notice()`, and the `OnNotice`
handler drains the queue on the UI thread. `Invoke` (synchronous) additionally blocks
the worker on a channel until the handler replies.

## Direct3D ownership

The device, context, swap chain and every COM resource are held by the renderer struct
as `windows` COM smart pointers; `Dispose()` in C# becomes `drop`. The swap chain is
created with `CreateSwapChainForHwnd` against the `ExternCanvas` HWND. Constant-buffer
structs are `#[repr(C)]` with the same field order and padding as the C#
`[StructLayout(LayoutKind.Sequential)]` types.

## Resources

The `.resx` files embed toolbar bitmaps, form icons and FastColoredTextBox colour blobs
as base64. `rust/tools/extract_resx.py` has written them to `rust/res/` (identical blobs
deduplicated into `rust/res/shared/`), with `rust/res/manifest.json` mapping
`"<resx path>::<resource name>"` to the file holding the bytes. Ports load them with
`include_bytes!` and hand them to `nwg::Bitmap::from_bin` / `nwg::Icon::from_bin`.
`CodeWalker.Core/Resources/magic.dat` is referenced by path from the C# resx and is
embedded the same way.

## Settings

`Properties.Settings` (79 user settings) is a .NET `user.config` XML file under
`%LOCALAPPDATA%`. The port reads and writes the same file at the same path so an
existing CodeWalker installation keeps its settings.

## Shaders

The HLSL sources in `CodeWalker.Shaders/` are compiled by the C# solution to
`Shaders/*.cso`. The Rust app reads the same `.cso` files from the `Shaders/` directory
next to the executable, so shader binaries are shared between both builds and the HLSL
is not ported.

## Big files

Files over 4000 lines become a directory module split into parts
(`rel_file/mod.rs` + `rel_file/dat151.rs` + ...), and tabular files
(`MetaNames.cs`, `PsoTypes.cs`, key tables) are generated by scripts under
`rust/tools/` rather than hand-ported. See PORTING-GUIDE.md rules 20-21.
