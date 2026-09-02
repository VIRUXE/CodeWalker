# Architecture

## Project to crate map

| C# project                  | Kind    | Rust crate                 | Notes |
|-----------------------------|---------|----------------------------|-------|
| CodeWalker.Core             | library | `codewalker-core`          | Game file formats, RPF, meta/PSO, resources, world data. No UI. |
| CodeWalker.WinForms         | library | `codewalker-winforms`      | Custom controls: TextBoxFix, TreeViewFix, PropertyGridFix, QuaternionBox, STNodeEditor. |
| CodeWalker                  | exe     | `codewalker` (lib + bin)   | Forms, Project window, Direct3D 11 renderer, tools. Library so launchers can reuse forms. |
| CodeWalker.ModManager       | exe     | `codewalker-modmanager`    | |
| CodeWalker.ErrorReport      | exe     | `codewalker-errorreport`   | |
| CodeWalker.Peds             | exe     | `codewalker-peds`          | Launcher: runs `PedsForm` from `codewalker`. |
| CodeWalker.Vehicles         | exe     | `codewalker-vehicles`      | Launcher: runs `VehicleForm`. |
| CodeWalker.RPFExplorer      | exe     | `codewalker-rpfexplorer`   | Launcher: runs `ExploreForm`. |
| CodeWalker.Gen9Converter    | exe     | `codewalker-gen9converter` | Launcher: runs `ConvertAssetsForm`. |
| CodeWalker.Shaders          | HLSL    | (none)                     | Precompiled `.cso` files in `Shaders/` are loaded at runtime, as in C#. |

## Framework and NuGet replacements

| .NET / NuGet dependency            | Used by            | Rust replacement |
|------------------------------------|--------------------|------------------|
| SharpDX.Mathematics                | Core, App, WinForms| `sharpdx-math` crate: same types, same semantics (row-major `Matrix`, `Quaternion` order, `BoundingBox`, `Color`, `Half`...). |
| SharpDX.Direct3D11 / DXGI          | App renderer       | `windows` crate `Win32::Graphics::Direct3D11` / `Dxgi` bindings, called directly. |
| SharpDX.D3DCompiler                | App (FXC tools)    | `windows` crate `Win32::Graphics::Direct3D::Fxc`. |
| SharpDX.XInput                     | App input          | `windows` crate `Win32::UI::Input::XboxController`. |
| SharpDX.XAudio2                    | App audio          | `windows` crate `Win32::Media::Audio::XAudio2`. |
| SharpDX.WIC                        | App texture export | `windows` crate `Win32::Graphics::Imaging`. |
| System.Windows.Forms               | App, WinForms      | `winforms` crate: Form/Control model over Win32 common controls, message loop, dialogs, GDI drawing. |
| System.Drawing                     | App, WinForms      | `winforms` crate (`drawing` module): Point/Size/Rectangle/Color/Font/Bitmap/Graphics over GDI/GDI+. |
| DockPanelSuite (WeifenLuo)         | Project, Explorer  | `dockpanel` crate: DockPanel, DockContent, VS2015 theme, tool strip extender. |
| FastColoredTextBox (FCTB)          | Text/XML/Meta forms| `fctb` crate: same editor, same syntax highlighting styles used by CodeWalker. |
| System.Xml (XmlDocument DOM)       | Core meta XML      | DOM in `codewalker-core::xml` mirroring the `XmlDocument`/`XmlNode` API surface CodeWalker uses. |
| System.IO.Compression (Deflate)    | Core RPF           | `flate2` (miniz backend, pure Rust). |
| System.Security.Cryptography (AES) | Core RPF           | `aes` crate (ECB/CBC as used by `GTACrypto`). |
| System.Threading / Tasks           | Core, App          | `std::thread`, `std::sync`, channels. Same threads, same lock scopes. |
| System.Linq                        | everywhere         | iterator chains; semantics preserved case by case. |

## Dependency direction

```
sharpdx-math  <-  codewalker-core  <-  codewalker  <-  launchers
windows       <-  winforms         <-  codewalker-winforms, dockpanel, fctb  <-  codewalker
```

`codewalker-core` never depends on UI or Direct3D, exactly like the
`netstandard2.0` C# project. Everything Win32 lives in `winforms` and above.

## Shaders

The HLSL sources in `CodeWalker.Shaders/` are compiled by the C# solution
to `Shaders/*.cso`. The Rust app reads the same `.cso` files from the
`Shaders/` directory next to the executable via `PathUtil::read_all_bytes`,
so shader binaries are shared between both builds and the HLSL is not ported.

## Threading model

CodeWalker uses a UI thread (WinForms message loop) plus worker threads for
game file loading (`GameFileCache`), rendering (`WorldForm` render loop) and
background tasks. The port keeps the same thread boundaries and marshals back
to the UI thread with `Control::invoke` / `begin_invoke` implemented via
`PostMessage` to the form's window, matching `Control.Invoke` semantics.
