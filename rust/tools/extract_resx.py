#!/usr/bin/env python3
"""Extract binary resources embedded in the C# .resx files.

WinForms designers embed toolbar images, form icons and a few serialized
objects as base64 blobs. The Rust build needs them as plain files so that
`include_bytes!` can pick them up. Output goes to rust/res/<Project>/...,
identical blobs are written once, and rust/res/manifest.json maps every
"<resx path>::<resource name>" to the file that holds its bytes.
"""
import base64
import glob
import hashlib
import json
import os
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "rust", "res")

MAGICS = [
    (b"\x89PNG", "png"),
    (b"BM", "bmp"),
    (b"GIF8", "gif"),
    (b"\xff\xd8\xff", "jpg"),
    (b"\x00\x00\x01\x00", "ico"),
]


def sniff(data):
    for magic, ext in MAGICS:
        if data.startswith(magic):
            return ext
    return "bin"


def existing_icons():
    known = {}
    for p in glob.glob(os.path.join(ROOT, "**", "*.ico"), recursive=True):
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        if rel.startswith("rust/") or "/bin/" in rel or "/obj/" in rel:
            continue
        with open(p, "rb") as f:
            known[hashlib.sha1(f.read()).hexdigest()] = rel
    return known


def collect():
    """Yield (resx rel path, project, form, resource name, kind, bytes)."""
    for resx in sorted(glob.glob(os.path.join(ROOT, "**", "*.resx"), recursive=True)):
        rel = os.path.relpath(resx, ROOT).replace(os.sep, "/")
        if rel.startswith("rust/") or "/bin/" in rel or "/obj/" in rel:
            continue
        root = ET.parse(resx).getroot()
        project = rel.split("/")[0]
        form = os.path.splitext(os.path.basename(rel))[0]
        for d in root.findall("data"):
            mt = d.get("mimetype", "")
            if not mt:
                continue
            name = d.get("name")
            v = d.find("value")
            raw = base64.b64decode((v.text or "").strip()) if v is not None else b""
            if mt == "application/x-microsoft.net.object.bytearray.base64":
                kind = d.get("type", "").split(",")[0].strip()
            elif mt == "application/x-microsoft.net.object.binary.base64":
                kind = "BinaryFormatter"  # .NET BinaryFormatter payload, kept verbatim
            else:
                continue
            yield rel, project, form, name, kind, raw


def main():
    os.makedirs(OUT, exist_ok=True)
    known_icons = existing_icons()
    entries = list(collect())
    uses = {}
    for _, _, _, _, _, data in entries:
        digest = hashlib.sha1(data).hexdigest()
        uses[digest] = uses.get(digest, 0) + 1
    manifest = {}
    seen = {}
    count = 0
    for rel, project, form, name, kind, data in entries:
        digest = hashlib.sha1(data).hexdigest()
        key = f"{rel}::{name}"
        if digest in known_icons:
            manifest[key] = {"file": known_icons[digest], "kind": kind, "bytes": len(data)}
            continue
        if digest in seen:
            manifest[key] = {"file": seen[digest], "kind": kind, "bytes": len(data)}
            continue
        ext = sniff(data)
        clean = name.replace("$", "")
        if uses[digest] > 1:
            outdir = os.path.join(OUT, "shared")
            fname = f"{clean}-{digest[:8]}.{ext}"
        else:
            outdir = os.path.join(OUT, project, form)
            fname = f"{clean}.{ext}"
        os.makedirs(outdir, exist_ok=True)
        with open(os.path.join(outdir, fname), "wb") as f:
            f.write(data)
        outrel = os.path.relpath(os.path.join(outdir, fname), ROOT).replace(os.sep, "/")
        seen[digest] = outrel
        manifest[key] = {"file": outrel, "kind": kind, "bytes": len(data)}
        count += 1
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"{len(manifest)} resources, {count} unique files written under rust/res/")


if __name__ == "__main__":
    main()
