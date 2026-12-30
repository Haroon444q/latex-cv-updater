#!/usr/bin/env python3
"""Deterministic bilingual (EN + DE) LaTeX CV builder and 1-page verifier.

Reads a bilingual master_cv.yaml, renders cv_en.tex and cv_de.tex from
assets/cv_template.tex via Jinja2, optionally compiles with pdflatex,
and enforces a strict 1-page PDF budget.
"""

from __future__ import annotations

import argparse
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import jinja2
import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_TEMPLATE = SKILL_DIR / "assets" / "cv_template.tex"

DEFAULT_HEADINGS = {
    "en": {
        "education": "Education",
        "experience": "Experience",
        "projects": "Selected Projects",
        "skills": "Technical Skills",
        "languages_interests": "Languages & Interests",
        "languages_label": "Languages",
        "interests_label": "Interests",
    },
    "de": {
        "education": "Studium",
        "experience": "Berufserfahrung",
        "projects": "Ausgewählte Projekte",
        "skills": "Technische Kenntnisse",
        "languages_interests": "Sprachen & Interessen",
        "languages_label": "Sprachen",
        "interests_label": "Interessen",
    },
}

BABEL_MAP = {
    "en": "english",
    "de": "ngerman",
}

LATEX_SPECIAL_RE = re.compile(r"([\\&%$#_{}~^])")
LATEX_REPLACEMENTS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
BACKTICK_RE = re.compile(r"`([^`]+)`")


def tex_escape(value: Any) -> str:
    """Escape LaTeX special characters in plain text."""
    if value is None:
        return ""
    text = str(value)
    return LATEX_SPECIAL_RE.sub(lambda m: LATEX_REPLACEMENTS[m.group(1)], text)


def tex_rich(value: Any) -> str:
    """Escape LaTeX text while converting `backticks` to \\texttt{...}."""
    if value is None:
        return ""
    text = str(value)
    parts: list[str] = []
    last = 0
    for match in BACKTICK_RE.finditer(text):
        parts.append(tex_escape(text[last : match.start()]))
        code_text = tex_escape(match.group(1))
        parts.append(r"\texttt{" + code_text + "}")
        last = match.end()
    parts.append(tex_escape(text[last:]))
    return "".join(parts)


def pick_lang(value: Any, lang: str, field_path: str) -> Any:
    """Extract the requested language from a bilingual dict or return scalar."""
    if isinstance(value, dict) and ("en" in value or "de" in value):
        if lang not in value:
            raise ValueError(f"Missing '{lang}' translation at '{field_path}'")
        return value[lang]
    return value


def is_active(item: dict[str, Any]) -> bool:
    """Return True unless the item explicitly sets active: false."""
    return bool(item.get("active", True))


def build_context(data: dict[str, Any], lang: str) -> tuple[dict[str, Any], dict[str, int]]:
    """Build Jinja2 rendering context for a single language and compute stats."""
    profile_raw = data.get("profile")
    if not isinstance(profile_raw, dict):
        raise ValueError("YAML must contain a 'profile' mapping.")

    name = pick_lang(profile_raw.get("name"), lang, "profile.name")
    headline = pick_lang(profile_raw.get("headline"), lang, "profile.headline")
    location = pick_lang(profile_raw.get("location"), lang, "profile.location")
    phone = profile_raw.get("phone", "")
    email = profile_raw.get("email", "")

    contact_parts = [tex_escape(p) for p in (location, phone, email) if p]
    contact_line = " $|$ ".join(contact_parts)

    links_parts: list[str] = []
    for idx, link in enumerate(profile_raw.get("links", []) or []):
        label = pick_lang(link.get("label"), lang, f"profile.links[{idx}].label")
        url = pick_lang(link.get("url"), lang, f"profile.links[{idx}].url")
        if label and url:
            links_parts.append(f"{tex_escape(label)}: {tex_escape(url)}")
        elif url:
            links_parts.append(tex_escape(url))
    links_line = " $|$ ".join(links_parts)

    headings = dict(DEFAULT_HEADINGS[lang])
    custom_headings = data.get("headings") or {}
    for key, val in custom_headings.items():
        if key in headings:
            headings[key] = pick_lang(val, lang, f"headings.{key}")

    education: list[dict[str, Any]] = []
    for idx, edu in enumerate(data.get("education", []) or []):
        if not is_active(edu):
            continue
        bullets = [
            pick_lang(b, lang, f"education[{idx}].bullets[{bi}]")
            for bi, b in enumerate(edu.get("bullets", []) or [])
        ]
        education.append(
            {
                "institution": pick_lang(edu.get("institution"), lang, f"education[{idx}].institution"),
                "date": pick_lang(edu.get("date"), lang, f"education[{idx}].date"),
                "degree": pick_lang(edu.get("degree"), lang, f"education[{idx}].degree"),
                "location": pick_lang(edu.get("location"), lang, f"education[{idx}].location"),
                "bullets": bullets,
            }
        )

    experience: list[dict[str, Any]] = []
    for idx, exp in enumerate(data.get("experience", []) or []):
        if not is_active(exp):
            continue
        bullets = [
            pick_lang(b, lang, f"experience[{idx}].bullets[{bi}]")
            for bi, b in enumerate(exp.get("bullets", []) or [])
        ]
        experience.append(
            {
                "organization": pick_lang(exp.get("organization"), lang, f"experience[{idx}].organization"),
                "date": pick_lang(exp.get("date"), lang, f"experience[{idx}].date"),
                "role": pick_lang(exp.get("role"), lang, f"experience[{idx}].role"),
                "location": pick_lang(exp.get("location"), lang, f"experience[{idx}].location"),
                "bullets": bullets,
            }
        )

    all_projects = data.get("projects", []) or []
    projects: list[dict[str, Any]] = []
    archived_projects = 0
    for idx, proj in enumerate(all_projects):
        if not is_active(proj):
            archived_projects += 1
            continue
        bullets = [
            pick_lang(b, lang, f"projects[{idx}].bullets[{bi}]")
            for bi, b in enumerate(proj.get("bullets", []) or [])
        ]
        projects.append(
            {
                "title": pick_lang(proj.get("title"), lang, f"projects[{idx}].title"),
                "stack": pick_lang(proj.get("stack"), lang, f"projects[{idx}].stack"),
                "date": pick_lang(proj.get("date"), lang, f"projects[{idx}].date"),
                "bullets": bullets,
            }
        )

    skills: list[dict[str, Any]] = []
    for idx, skill in enumerate(data.get("skills", []) or []):
        if not is_active(skill):
            continue
        skills.append(
            {
                "category": pick_lang(skill.get("category"), lang, f"skills[{idx}].category"),
                "items": pick_lang(skill.get("items"), lang, f"skills[{idx}].items"),
            }
        )

    languages = pick_lang(data.get("languages"), lang, "languages") if data.get("languages") else ""
    interests = pick_lang(data.get("interests"), lang, "interests") if data.get("interests") else ""

    # Estimate line density on A4 (10pt, 1in margin expansion) for --tex-only feedback
    est_lines = 5  # Header
    if education:
        est_lines += 2
        for e in education:
            est_lines += 2 + sum(max(1, math.ceil(len(b) / 96)) for b in e["bullets"])
    if experience:
        est_lines += 2
        for e in experience:
            est_lines += 2 + sum(max(1, math.ceil(len(b) / 96)) for b in e["bullets"])
    if projects:
        est_lines += 2
        for p in projects:
            est_lines += 1 + sum(max(1, math.ceil(len(b) / 96)) for b in p["bullets"])
    if skills:
        est_lines += 2 + sum(max(1, math.ceil((len(s["category"]) + len(s["items"]) + 2) / 102)) for s in skills)
    if languages or interests:
        est_lines += 2 + (1 if languages else 0) + (1 if interests else 0)

    stats = {
        "active_projects": len(projects),
        "archived_projects": archived_projects,
        "total_bullets": (
            sum(len(e["bullets"]) for e in education)
            + sum(len(e["bullets"]) for e in experience)
            + sum(len(p["bullets"]) for p in projects)
        ),
        "estimated_lines": est_lines,
    }

    doc_comment = "English CV in LaTeX" if lang == "en" else "German CV (Lebenslauf) in LaTeX"

    ctx = {
        "doc_comment": doc_comment,
        "babel_lang": BABEL_MAP[lang],
        "profile": {"name": name, "headline": headline},
        "contact_line": contact_line,
        "links_line": links_line,
        "headings": headings,
        "education": education,
        "experience": experience,
        "projects": projects,
        "skills": skills,
        "languages": languages,
        "interests": interests,
    }
    return ctx, stats


def render_tex(template_path: Path, context: dict[str, Any]) -> str:
    """Render LaTeX template using non-colliding Jinja2 delimiters."""
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(template_path.parent)),
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="<<",
        variable_end_string=">>",
        comment_start_string="<#",
        comment_end_string="#>",
        trim_blocks=True,
        lstrip_blocks=True,
        autoescape=False,
    )
    env.filters["tex_escape"] = tex_escape
    env.filters["tex_rich"] = tex_rich
    template = env.get_template(template_path.name)
    rendered = template.render(**context)
    if "<built-in method" in rendered:
        raise RuntimeError("Template rendered a Python built-in method; check dict key access.")
    return rendered.rstrip() + "\n"


def count_pdf_pages(pdf_path: Path) -> int:
    """Count pages in a compiled PDF via pdfinfo or pure-Python PDF parsing."""
    pdfinfo_bin = shutil.which("pdfinfo")
    if pdfinfo_bin:
        res = subprocess.run(
            [pdfinfo_bin, str(pdf_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            match = re.search(r"^Pages:\s+(\d+)", res.stdout, re.MULTILINE)
            if match:
                return int(match.group(1))

    # Pure-Python fallback: inspect root /Pages /Count in PDF bytes
    raw = pdf_path.read_bytes()
    counts = [
        int(m.group(1))
        for m in re.finditer(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", raw, re.DOTALL)
    ]
    if counts:
        return max(counts)

    # Secondary fallback: count individual /Type /Page objects
    leaf_pages = re.findall(rb"/Type\s*/Page\b(?!s)", raw)
    if leaf_pages:
        return len(leaf_pages)

    raise RuntimeError(f"Unable to determine page count for {pdf_path}")


def find_pdflatex() -> str | None:
    """Locate pdflatex on PATH or standard Windows MiKTeX / TeX Live directories."""
    found = shutil.which("pdflatex")
    if found:
        return found

    candidates: list[Path] = []
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(
            Path(local_app_data) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64" / "pdflatex.exe"
        )
    candidates.extend(
        [
            Path(r"C:\Program Files\MiKTeX\miktex\bin\x64\pdflatex.exe"),
            Path(r"C:\Program Files (x86)\MiKTeX\miktex\bin\pdflatex.exe"),
        ]
    )
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def compile_latex(tex_path: Path, output_dir: Path, keep_aux: bool, pdflatex_bin: str) -> Path:
    """Compile a .tex file to PDF using pdflatex (2 passes)."""
    cmd = [
        pdflatex_bin,
        "-interaction=nonstopmode",
        "-halt-on-error",
        f"-output-directory={output_dir}",
        str(tex_path),
    ]

    for run in (1, 2):
        res = subprocess.run(
            cmd,
            cwd=str(output_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if res.returncode != 0:
            tail = "\n".join(res.stdout.splitlines()[-30:])
            err_tail = "\n".join(res.stderr.splitlines()[-15:])
            details = "\n".join(part for part in (tail, err_tail) if part)
            raise RuntimeError(
                f"pdflatex failed on pass {run} for {tex_path.name}:\n{details}"
            )

    pdf_path = output_dir / f"{tex_path.stem}.pdf"
    if not pdf_path.exists():
        raise RuntimeError(f"Expected PDF not produced: {pdf_path}")

    if not keep_aux:
        for ext in (".aux", ".log", ".out"):
            aux_file = output_dir / f"{tex_path.stem}{ext}"
            if aux_file.exists():
                aux_file.unlink()

    return pdf_path


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build bilingual (EN + DE) LaTeX CVs from a single YAML file."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("context/cv/master_cv.yaml"),
        help="Path to master_cv.yaml (default: context/cv/master_cv.yaml)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory for .tex and .pdf files (default: <input_dir>/output)",
    )
    parser.add_argument(
        "--template",
        type=Path,
        default=DEFAULT_TEMPLATE,
        help="Path to Jinja2 LaTeX template (default: assets/cv_template.tex)",
    )
    parser.add_argument(
        "--lang",
        choices=("en", "de", "both"),
        default="both",
        help="Language version(s) to generate (default: both)",
    )
    parser.add_argument(
        "--tex-only",
        action="store_true",
        help="Generate .tex files only without invoking pdflatex",
    )
    parser.add_argument(
        "--require-pdf",
        action="store_true",
        help="Fail with non-zero exit code if pdflatex is not installed",
    )
    parser.add_argument(
        "--keep-aux",
        action="store_true",
        help="Keep .aux, .log, and .out files after pdflatex succeeds",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    input_path: Path = args.input.resolve()
    if not input_path.exists():
        print(f"ERROR: Input YAML not found: {input_path}", file=sys.stderr)
        return 1

    template_path: Path = args.template.resolve()
    if not template_path.exists():
        print(f"ERROR: LaTeX template not found: {template_path}", file=sys.stderr)
        return 1

    output_dir: Path = (
        args.output_dir.resolve() if args.output_dir else (input_path.parent / "output")
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)

    if not isinstance(data, dict):
        print("ERROR: master_cv.yaml must contain a top-level YAML mapping.", file=sys.stderr)
        return 1

    langs = ("en", "de") if args.lang == "both" else (args.lang,)
    pdflatex_bin = find_pdflatex()
    pdflatex_available = pdflatex_bin is not None

    if not args.tex_only and not pdflatex_available and args.require_pdf:
        print(
            "ERROR: pdflatex is not installed or not on PATH (--require-pdf set).",
            file=sys.stderr,
        )
        return 1

    page_violations: list[str] = []
    summary_rows: list[str] = []

    for lang in langs:
        try:
            ctx, stats = build_context(data, lang)
            rendered = render_tex(template_path, ctx)
        except Exception as exc:
            print(f"ERROR [{lang}]: {exc}", file=sys.stderr)
            return 1

        tex_path = output_dir / f"cv_{lang}.tex"
        tex_path.write_text(rendered, encoding="utf-8")
        print(
            f"[OK] Generated {tex_path} "
            f"(active projects: {stats['active_projects']}, "
            f"archived: {stats['archived_projects']}, "
            f"bullets: {stats['total_bullets']}, "
            f"est. lines: {stats['estimated_lines']})"
        )

        if stats["estimated_lines"] > 60:
            print(
                f"[WARN] cv_{lang}.tex estimated density is high ({stats['estimated_lines']} lines). "
                "Verify 1-page fit or set active: false on an older project."
            )

        if not args.tex_only and pdflatex_available and pdflatex_bin:
            try:
                pdf_path = compile_latex(
                    tex_path, output_dir, keep_aux=args.keep_aux, pdflatex_bin=pdflatex_bin
                )
                pages = count_pdf_pages(pdf_path)
            except Exception as exc:
                print(f"ERROR [{lang}]: {exc}", file=sys.stderr)
                return 1

            if pages == 1:
                print(f"[OK] Compiled {pdf_path} (1 page - PASS)")
                summary_rows.append(
                    f"  - cv_{lang}.pdf: 1 page (PASS) | active projects: {stats['active_projects']}, archived: {stats['archived_projects']}"
                )
            else:
                msg = (
                    f"[OVERFLOW] {pdf_path.name} compiled to {pages} pages "
                    "(strict 1-page limit exceeded! Tighten phrasing first; if still >1 page, "
                    "propose One-In, One-Out cuts or set active: false on an older project. "
                    "NEVER shrink fonts or margins.)"
                )
                print(msg, file=sys.stderr)
                page_violations.append(msg)
                summary_rows.append(
                    f"  - cv_{lang}.pdf: {pages} pages (OVERFLOW - FAIL) | active projects: {stats['active_projects']}, archived: {stats['archived_projects']}"
                )
        else:
            summary_rows.append(
                f"  - cv_{lang}.tex: generated (PDF skipped) | est. lines: {stats['estimated_lines']}"
            )

    if not args.tex_only and not pdflatex_available:
        print(
            "[INFO] pdflatex not found on PATH or standard MiKTeX folders; generated .tex files only. "
            "Upload to Overleaf or install MiKTeX / TeX Live to compile PDFs and verify exact page count."
        )

    print("\nBUILD SUMMARY")
    for row in summary_rows:
        print(row)
    if page_violations:
        print("RESULT: OVERFLOW (exit code 2)")
        return 2
    print("RESULT: PASS" if (not args.tex_only and pdflatex_available) else "RESULT: TEX_ONLY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
