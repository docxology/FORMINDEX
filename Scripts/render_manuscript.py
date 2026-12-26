#!/usr/bin/env python3
"""Validate, render, and verify docs/manuscript/ offline with a deterministic manifest."""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
import yaml

MANUSCRIPT_DIR = Path("docs/manuscript")
DEFAULT_OUTPUT_DIR = Path("output/manuscript")
RENDER_SCHEMA = "docxology-manuscript-render/2"
SOURCE_DATE_EPOCH = "1798156800"
_PLACEHOLDER = re.compile(r"\{\{[^{}]+\}\}|<<[A-Z][A-Z0-9_]+>>")

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def _check(check_id, level, ok, detail):
    return {"check": check_id, "level": level, "status": "pass" if ok else ("fail" if level == "required" else "warn"), "detail": detail}

def _load_config(root: Path):
    p = root / MANUSCRIPT_DIR / "config.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("docs/manuscript/config.yaml must contain a mapping")
    return data

def _listed(root: Path, config):
    value = config.get("files")
    names, errors = [], []
    if not isinstance(value, list) or not value:
        return [], ["config.yaml: files must be a non-empty list"]
    base = (root / MANUSCRIPT_DIR).resolve()
    for item in value:
        if not isinstance(item, str) or not item.strip():
            errors.append(f"config.yaml: invalid file entry {item!r}"); continue
        cand = (base / item).resolve()
        if not cand.is_relative_to(base):
            errors.append(f"config.yaml: file escapes docs/manuscript/: {item}"); continue
        names.append(item)
    return names, errors

def validate_manuscript(root: Path):
    root = Path(root).resolve(); base = root / MANUSCRIPT_DIR; checks = []
    checks.append(_check("manuscript.dir", "required", base.is_dir(), str(MANUSCRIPT_DIR)))
    cp = base / "config.yaml"
    checks.append(_check("manuscript.config", "required", cp.is_file(), str(MANUSCRIPT_DIR / "config.yaml")))
    checks.append(_check("manuscript.readme", "required", (base / "README.md").is_file(), str(MANUSCRIPT_DIR / "README.md")))
    bib = base / "references.bib"
    checks.append(_check("manuscript.references", "required", bib.is_file() and bib.stat().st_size > 0, str(MANUSCRIPT_DIR / "references.bib")))
    if not cp.is_file():
        return checks
    try:
        config = _load_config(root)
    except (OSError, ValueError, yaml.YAMLError) as e:
        checks.append(_check("manuscript.config.parse", "required", False, f"cannot parse config.yaml: {e}")); return checks
    paper = config.get("paper") if isinstance(config.get("paper"), dict) else {}
    title = paper.get("title"); version = paper.get("version")
    checks.append(_check("manuscript.title", "required", isinstance(title, str) and bool(title.strip()), repr(title)))
    checks.append(_check("manuscript.version", "required", isinstance(version, str) and bool(version.strip()), repr(version)))
    authors = config.get("authors")
    ok = isinstance(authors, list) and bool(authors) and all(isinstance(a, dict) and (a.get("name") or a.get("family-names") or a.get("family")) for a in authors)
    checks.append(_check("manuscript.authors", "required", ok, f"{len(authors) if isinstance(authors, list) else 0} author(s)"))
    pub = config.get("publication")
    checks.append(_check("manuscript.publication", "recommended", isinstance(pub, dict) and bool(pub), "config.yaml publication block"))
    names, errors = _listed(root, config)
    checks.append(_check("manuscript.files", "required", not errors and bool(names), "; ".join(errors) or f"{len(names)} sections"))
    missing, placeholders = [], []
    for n in names:
        c = base / n
        if not c.is_file() or c.stat().st_size == 0:
            missing.append(n); continue
        if _PLACEHOLDER.search(c.read_text(encoding="utf-8", errors="replace")):
            placeholders.append(n)
    checks.append(_check("manuscript.files.exist", "required", not missing, ", ".join(missing) or "all present and non-empty"))
    checks.append(_check("manuscript.placeholders", "required", not placeholders, ", ".join(placeholders) or "no unresolved placeholders"))
    checks.append(_check("manuscript.figures", "recommended", (base / "figures").is_dir(), str(MANUSCRIPT_DIR / "figures")))
    return checks

def _fallback_html(md: str, title: str) -> str:
    body = []
    in_list = False
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines: continue
        h = re.match(r"^(#{1,6})\s+(.*)$", lines[0])
        if h and len(lines) == 1:
            if in_list: body.append("</ul>"); in_list = False
            lvl = len(h.group(1)); body.append(f"<h{lvl}>{html.escape(h.group(2))}</h{lvl}>"); continue
        if all(l.startswith(("- ", "* ")) for l in lines):
            if not in_list: body.append("<ul>"); in_list = True
            for l in lines: body.append(f"<li>{html.escape(l[2:])}</li>")
            continue
        if in_list: body.append("</ul>"); in_list = False
        body.append("<p>" + html.escape(" ".join(lines)) + "</p>")
    if in_list: body.append("</ul>")
    return ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            f"<title>{html.escape(title)}</title>\n"
            "<style>body{max-width:52rem;margin:2rem auto;padding:0 1.25rem;font:16px/1.55 system-ui,sans-serif;}"
            "code,pre{font-family:ui-monospace,monospace;}</style>\n</head>\n<body>\n" + "\n".join(body) + "\n</body>\n</html>\n")

def render_manuscript(root: Path, output_dir=None, formats=("md", "html", "pdf")):
    root = Path(root).resolve(); checks = validate_manuscript(root)
    failures = [c for c in checks if c["status"] == "fail"]
    if failures:
        raise ValueError("manuscript validation failed: " + "; ".join(c["check"] for c in failures))
    config = _load_config(root); base = root / MANUSCRIPT_DIR; names, _ = _listed(root, config)
    paper = config["paper"]; title = str(paper["title"]); version = str(paper["version"])
    out = (Path(output_dir) if output_dir else root / DEFAULT_OUTPUT_DIR).resolve(); out.mkdir(parents=True, exist_ok=True)
    combined = "\n\n".join((base / n).read_text(encoding="utf-8").strip() for n in names) + "\n"
    combined_path = out / "_combined_manuscript.md"; combined_path.write_text(combined, encoding="utf-8")
    env = dict(os.environ); env["SOURCE_DATE_EPOCH"] = SOURCE_DATE_EPOCH
    renderers = {"md": "builtin-concat"}; outputs = {"_combined_manuscript.md": _sha256(combined_path)}; skipped = []
    requested = tuple(formats)
    if "html" in requested:
        html_path = out / "manuscript.html"; pandoc = shutil.which("pandoc")
        if pandoc:
            hp = out / ".manuscript-header.html"
            hp.write_text("<style>body{max-width:52rem;margin:2rem auto;padding:0 1.25rem;font:16px/1.55 system-ui,sans-serif;}pre,code{font-family:ui-monospace,monospace;}table{border-collapse:collapse;}td,th{padding:.25rem .5rem;border:1px solid #999;}</style>\n", encoding="utf-8")
            r = subprocess.run([pandoc, str(combined_path), "-f", "markdown", "-t", "html5", "--standalone", "-H", str(hp), "-o", str(html_path)], cwd=out, env=env, capture_output=True, text=True)
            hp.unlink(missing_ok=True)
            if r.returncode != 0: raise RuntimeError(f"pandoc failed: {r.stderr[-1000:]}")
            renderers["html"] = "pandoc"
        else:
            html_path.write_text(_fallback_html(combined, title), encoding="utf-8"); renderers["html"] = "builtin-html"
        outputs["manuscript.html"] = _sha256(html_path)
    if "pdf" in requested:
        pdf_path = out / "manuscript.pdf"; pandoc, xelatex = shutil.which("pandoc"), shutil.which("xelatex")
        if pandoc and xelatex:
            r = subprocess.run([pandoc, str(combined_path), "-f", "markdown", "-o", str(pdf_path), "--pdf-engine=xelatex", "-V", "geometry:margin=1in", "-V", "fontsize=11pt", "--metadata", f"title={title}"], cwd=out, env=env, capture_output=True, text=True)
            if r.returncode != 0: raise RuntimeError(f"pdf render failed: {r.stderr[-1000:]}")
            outputs["manuscript.pdf"] = _sha256(pdf_path); renderers["pdf"] = "pandoc+xelatex"
        else:
            skipped.append("pdf")
    manifest = {"schema": RENDER_SCHEMA, "title": title, "version": version,
                "sources": {n: _sha256(base / n) for n in names}, "bibliography": _sha256(base / "references.bib"),
                "config": _sha256(base / "config.yaml"), "outputs": outputs, "formats": list(requested),
                "renderers": renderers, "skipped": skipped}
    (out / "render_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest

def check_manuscript(root: Path, output_dir=None):
    root = Path(root).resolve(); checks = validate_manuscript(root)
    out = (Path(output_dir) if output_dir else root / DEFAULT_OUTPUT_DIR).resolve()
    mp = out / "render_manifest.json"
    if not mp.is_file():
        checks.append(_check("manuscript.render.manifest", "required", False, f"missing {mp} (render first)")); return checks
    try:
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        checks.append(_check("manuscript.render.manifest", "required", False, f"invalid manifest: {e}")); return checks
    base = root / MANUSCRIPT_DIR
    stale = [n for n, d in (manifest.get("sources") or {}).items() if not (base / n).is_file() or _sha256(base / n) != d]
    checks.append(_check("manuscript.render.sources", "required", not stale, ", ".join(stale) or "sources match manifest"))
    bad = [n for n, d in (manifest.get("outputs") or {}).items() if not (out / n).is_file() or _sha256(out / n) != d]
    checks.append(_check("manuscript.render.outputs", "required", not bad, ", ".join(bad) or "outputs match manifest"))
    return checks

def _print(checks):
    failed = 0
    for c in checks:
        mark = {"pass": "PASS", "fail": "FAIL", "warn": "WARN"}.get(c["status"], c["status"].upper())
        if c["status"] == "fail": failed += 1
        print(f"[{mark}] {c['check']}: {c['detail']}")
    return 1 if failed else 0

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--output-dir", type=Path, default=None)
    ap.add_argument("--formats", default="md,html,pdf")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--validate-only", action="store_true")
    a = ap.parse_args(argv)
    if a.validate_only: return _print(validate_manuscript(a.root))
    if a.check: return _print(check_manuscript(a.root, a.output_dir))
    try:
        m = render_manuscript(a.root, a.output_dir, tuple(x.strip() for x in a.formats.split(",") if x.strip()))
    except (ValueError, RuntimeError) as e:
        print(f"manuscript render failed: {e}", file=sys.stderr); return 2
    print(f"rendered {m['title']} v{m['version']} -> {m['formats']} (skipped: {','.join(m['skipped']) or 'none'})")
    for n, d in sorted(m["outputs"].items()): print(f"  {n}: {d}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
