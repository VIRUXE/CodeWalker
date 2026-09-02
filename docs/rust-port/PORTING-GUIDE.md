# Porting guide

These rules apply to every file. They exist so that a reader can put the C#
and the Rust side by side and follow along line by line.

## File mapping

- One C# file becomes one Rust module with the same name in `snake_case`:
  `GameFiles/RpfFile.cs` -> `game_files/rpf_file.rs`.
- A WinForms form is one module covering both `X.cs` and `X.Designer.cs`;
  the designer's `InitializeComponent` becomes `initialize_component` in the
  same module, preserving control creation order, names, positions, sizes,
  anchors, docking, tab indices, text and event wiring.
- Every Rust file starts with `// Ported from: <path>[, <path>]` listing the
  C# files it covers. `rust/tools/port_status.py` reads these headers.
- Keep the C# comments. Keep `#region` markers as `// region: ...` comments.
- Keep the order of members inside a type as in the C# file.

## Naming

- Types keep their names: `RpfFile`, `YmapFile`, `MetaHash`.
- Methods, functions, fields and locals go to `snake_case`: `LoadFromRpf`
  becomes `load_from_rpf`, `EntityDefs` becomes `entity_defs`.
- Enum variants keep PascalCase; enum names keep their C# names.
- Constants and statics go to `SCREAMING_SNAKE_CASE`.
- Properties become a public field when they are plain auto-properties,
  or `name()` / `set_name()` methods when the C# getter/setter has logic.

## Language mapping

| C#                                   | Rust |
|--------------------------------------|------|
| `class` with data only               | `struct` with `pub` fields, `#[derive(Default, Clone)]` where the C# type is copyable by value semantics |
| `class` reference semantics shared across owners | `Rc<RefCell<T>>` on the UI thread; `Arc<Mutex<T>>` / `Arc<RwLock<T>>` where the C# object crosses threads |
| `struct`                             | `#[derive(Clone, Copy)] struct` |
| inheritance (base class)             | trait for the virtual surface + a `base: BaseType` field for inherited state; `Deref` is not used |
| `abstract` / `virtual` / `override`  | trait methods with default impls; overriding types implement the trait |
| `interface`                          | trait |
| `event` / delegate                   | `Vec<Box<dyn FnMut(...)>>` handler list, or a single `Option<Box<dyn FnMut>>` when C# only ever has one subscriber |
| `string` / `null`                    | `String` / `Option<String>`; nullable references become `Option<T>` |
| `byte[]`                             | `Vec<u8>` / `&[u8]` |
| `List<T>` / `Dictionary<K,V>` / `HashSet<T>` | `Vec<T>` / `HashMap<K,V>` / `HashSet<T>` (use `BTreeMap` only where C# relied on `SortedDictionary`) |
| `out` / `ref` parameters             | `&mut T` or a returned tuple, whichever keeps the call site readable |
| exceptions                           | `Result<T, Error>` where the C# caller catches; `panic!` only where the C# code would crash the process |
| `try / catch (Exception) {}` swallow | `let _ = ...;` or explicit `if let Err` matching the swallowed scope |
| `lock (obj)`                         | `Mutex` guard covering the same statements |
| `Task.Run` / `Thread`                | `std::thread::spawn` |
| LINQ                                 | iterator chains; keep evaluation order and laziness where it matters |
| `BinaryReader` / `BinaryWriter`      | `DataReader` / `DataWriter` from `codewalker-core::game_files::utils::data` (ported from `Data.cs`) |
| `Marshal.PtrToStructure` / `StructureToPtr` | `bytemuck`-free manual reads through `DataReader`, or `unsafe { ptr.read_unaligned() }` for `#[repr(C)]` layouts |
| `unsafe`, pointers                   | `unsafe` blocks with a comment stating the C# origin |
| `float` / `double` / `int` / `uint` / `long` / `ulong` / `short` / `ushort` / `byte` / `sbyte` | `f32` / `f64` / `i32` / `u32` / `i64` / `u64` / `i16` / `u16` / `u8` / `i8` |
| `Vector3`, `Matrix`, `Quaternion`... | `sharpdx_math` types with the same operator and method semantics |

## Numeric semantics

- C# integer arithmetic is unchecked by default (wraps). Use `wrapping_*`
  in hashing, CRC, crypto and Jenkins hash code; elsewhere plain operators
  are acceptable when overflow cannot occur.
- `(int)floatValue` truncates toward zero; Rust `as i32` does the same but
  saturates instead of producing `int.MinValue`. Note the difference where
  the C# relies on it.
- `float.ToString()` / string formatting used for XML output must produce
  the same text. Use the `FloatUtil` helpers in `codewalker-core::utils`
  rather than `format!("{}", f)`.
- `Math.Round` in C# is banker's rounding; use `round_ties_even`.

## UI mapping (rule 10)

The UI is built with `native-windows-gui` (`nwg`) and its derive macro (`nwd`). These
are real Win32 windows and common controls, so the UI is unchanged. Do **not** build a
WinForms-shaped abstraction layer; write the form the way nwg wants it written.

- A form (`X.cs` + `X.Designer.cs`) becomes one module with a `#[derive(Default, NwgUi)]`
  struct. Each control the designer creates becomes a field, in the same order, with the
  same name in `snake_case`.
- Every property the designer sets is carried over verbatim into `#[nwg_control(...)]`:
  `position` from `Location`, `size` from `Size`, `text` from `Text`, `flags` from
  `Visible`/`Enabled`/style bits. Positions and sizes are copied exactly; do not
  re-lay-out a form.
- `Anchor`/`Dock` have no nwg equivalent. Use `nwg::GridLayout`/`FlexboxLayout` only
  where the C# used `Dock`; where the C# anchored controls, handle `OnResize` and move
  the controls the way the anchor flags say. Record any form where this is non-obvious
  in a comment.
- Events keep their C# handler names: `WorldButton_Click` becomes `world_button_click`,
  wired with `#[nwg_events( OnButtonClick: [Form::world_button_click] )]`.
- `MessageBox.Show` becomes `nwg::modal_info_message` / `modal_error_message` /
  `modal_fatal_message`, or `nwg::MessageParams` when the C# passes specific buttons.
- `OpenFileDialog` / `SaveFileDialog` / `FolderBrowserDialog` become `nwg::FileDialog`
  with `FileDialogAction::Open` / `Save` / `OpenDirectory`, keeping the same filter
  strings and titles.
- Controls nwg lacks come from `cw-controls` (`ToolStrip`, `PropertyGrid`,
  `SplitContainer`, `CheckedListBox`, `GroupBox`, virtual `ListView`, `Chart`) and are
  used through the same nwg builder pattern.
- `ExternCanvas` is the Direct3D render surface. Get its HWND with
  `let nwg::ControlHandle::Hwnd(h) = canvas.handle else { ... };`.

### Rule 11: `Invoke` / `BeginInvoke`

C# marshals to the UI thread with `Control.Invoke`. In nwg that is a `Notice`:

```rust
// C#: BeginInvoke(new Action(() => { StatusLabel.Text = msg; }));
self.status_queue.lock().unwrap().push_back(msg);
self.status_notice.notice();          // callable from any thread
// ... and on the UI thread:
// #[nwg_events( OnNotice: [Form::drain_status] )]
```

A synchronous `Invoke` additionally blocks the worker on a `mpsc` channel until the
`OnNotice` handler sends the reply back.

## Math mapping (rule 12)

`cw-math` re-exports `glam`. **glam and SharpDX disagree on convention**, so every
transform expression must be converted, not copied:

| SharpDX (C#) | glam (Rust) |
|---|---|
| row-major, row vectors (`v * M`) | column-major, column vectors (`M * v`) |
| `Matrix.Multiply(a, b)` / `a * b` | `b * a`  **(operands flipped)** |
| `Vector3.Transform(v, m)` (returns Vector4) | `m * v.extend(1.0)` |
| `Vector3.TransformCoordinate(v, m)` | `m.transform_point3(v)` |
| `Vector3.TransformNormal(v, m)` | `m.transform_vector3(v)` |
| `Matrix.Transpose(m)` | `m.transpose()` |
| `Matrix.Invert(m)` | `m.inverse()` |
| `m.M11 .. m.M44` (row, column) | `m.col(c)[r]`  **(indices swapped)** |
| `Matrix.RotationYawPitchRoll(y, p, r)` | `Mat4::from_euler(EulerRot::YXZ, y, p, r)` |
| `Quaternion.Multiply(a, b)` / `a * b` | `b * a`  **(operands flipped)** |
| `Vector3 * Vector3` (component-wise) | `a * b` (glam is component-wise too) |
| `Vector3.Normalize` / `Cross` / `Dot` | `.normalize()` / `.cross()` / `.dot()` |

Because a flipped operand order still compiles and still produces a matrix, this is the
single most dangerous class of error in the port. **Every ported line containing a
matrix or quaternion product carries a comment quoting the original C# expression**, so
a reviewer can check the flip without opening the C# file:

```rust
// C#: Matrix.Multiply(world, view)
let wv = view * world;
```

Constant-buffer layouts must still be written to the GPU in the byte order the HLSL
expects; where the C# uploaded a SharpDX `Matrix` directly, upload
`m.transpose().to_cols_array()` so the bytes are unchanged.

`BoundingBox`, `BoundingSphere`, `Ray`, `Plane`, `Vector2I`, `Half` and the .NET float
formatting helpers are not in glam and live in `cw-math` with the same method names and
semantics as the SharpDX originals.

## Direct3D mapping (rule 13)

- SharpDX wrapper objects become `windows` crate COM interfaces (`ID3D11Device`,
  `ID3D11DeviceContext`, `ID3D11Buffer`, ...). Ownership is handled by the `windows`
  crate; `Dispose()` calls become `drop`.
- Structs uploaded to constant buffers are `#[repr(C)]` with the same field order and
  padding as the C# `[StructLayout(LayoutKind.Sequential)]` types.
- Vertex layouts (`VertexTypes.cs`) keep their exact byte layout.
- `DataStream` / `DataBox` / `MapSubresource` become `Map` / `Unmap` with
  `std::ptr::copy_nonoverlapping` into `pData`.

## What not to do

- Do not restructure modules, merge files, or split files.
- Do not change control layouts, strings, shortcuts, or default settings.
- Do not add features, fix apparent bugs, or "simplify" logic. If a C# bug
  is found, port it and note it in `DECISIONS.md` under "Known upstream
  behaviour preserved".
- Do not introduce dependencies beyond those listed in `ARCHITECTURE.md`
  without recording the reason in `DECISIONS.md`.
- Do not write wrapper layers that imitate .NET or SharpDX APIs. Use nwg, glam and the
  other crates the way they are meant to be used; the fidelity requirement is about
  behaviour and pixels, not about API shape.
