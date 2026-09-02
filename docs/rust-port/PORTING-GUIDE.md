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

## WinForms mapping

- `Form` -> `winforms::Form`, `Control` -> `winforms::Control`. Each
  WinForms control type has a struct in `winforms` wrapping the Win32
  window class it corresponds to (`Button` -> `BUTTON`, `TextBox` ->
  `EDIT`, `ListView` -> `SysListView32`, `TreeView` -> `SysTreeView32`,
  `TabControl` -> `SysTabControl32`, `NumericUpDown` -> `EDIT` + `msctls_updown32`,
  `TrackBar` -> `msctls_trackbar32`, `ComboBox` -> `COMBOBOX`, and so on).
- `MenuStrip` / `ToolStrip` / `StatusStrip` / `ContextMenuStrip` are drawn by
  `winforms` to match the WinForms professional renderer.
- Properties set in `InitializeComponent` are set through methods with the
  same names on the Rust control (`set_location`, `set_size`, `set_anchor`,
  `set_dock`, `set_text`, `set_tab_index`, ...).
- Event handlers keep their C# names: `WorldButton_Click` becomes
  `world_button_click`, wired with `button.click().add(...)`.
- Dialogs (`OpenFileDialog`, `SaveFileDialog`, `FolderBrowserDialog`,
  `MessageBox`, `ColorDialog`) map to the Win32 common dialogs with the
  same options.

## Direct3D mapping

- SharpDX wrapper objects become `windows` crate COM interfaces
  (`ID3D11Device`, `ID3D11DeviceContext`, `ID3D11Buffer`, ...). Ownership is
  handled by the `windows` crate; `Dispose()` calls become `drop`.
- Structs uploaded to constant buffers are `#[repr(C)]` with the same field
  order and padding as the C# `[StructLayout(LayoutKind.Sequential)]` types.
- Vertex layouts (`VertexTypes.cs`) keep their exact byte layout.

## What not to do

- Do not restructure modules, merge files, or split files.
- Do not change control layouts, strings, shortcuts, or default settings.
- Do not add features, fix apparent bugs, or "simplify" logic. If a C# bug
  is found, port it and note it in `DECISIONS.md` under "Known upstream
  behaviour preserved".
- Do not introduce dependencies beyond those listed in `ARCHITECTURE.md`
  without recording the reason in `DECISIONS.md`.
