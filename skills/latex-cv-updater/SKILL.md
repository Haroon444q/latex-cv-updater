   ---
name: latex-cv-updater
description: Use when asked to update a bilingual (English and German) LaTeX CV, add or archive a project, update skills or experience, or rebuild CV .tex and .pdf files from master_cv.yaml.
argument-hint: [update request, e.g. add project, update skill, archive old project, or rebuild]
---

# Bilingual LaTeX CV Updater

Update and deterministically rebuild bilingual (English and German) ATS-friendly 1-page LaTeX CVs from a single YAML source of truth (`master_cv.yaml`).

## Core Rules (Non-Negotiable)

1. **Strict public vs. private separation:**
   - NEVER store personal names, contact details, repositories, or private paths inside `.agents/skills/latex-cv-updater/`.
   - Locate the user's private CV files from `CLAUDE.local.md` (defaulting to `context/cv/master_cv.yaml` and `context/cv/output/`).
   - If no private `master_cv.yaml` exists yet, copy `assets/master_cv.example.yaml` to `context/cv/master_cv.yaml` and confirm `context/cv/` is gitignored before editing.

2. **Zero-token deterministic rendering:**
   - NEVER edit generated `.tex` files (`cv_en.tex`, `cv_de.tex`) directly.
   - Make minimal, surgical edits ONLY to `master_cv.yaml`.
   - Always regenerate `.tex` and `.pdf` by running `scripts/build_cv.py`.

3. **Mandatory User-Input Gate (Project Additions & Updates):**
   - Whenever the user asks to add a **new project** or add/update an **achievement on an existing project**, STOP and ask the user for exact details BEFORE editing `master_cv.yaml`.
   - Ask in **ONE short numbered message** covering ONLY the items the user has not already provided:
     1. **Target & Role:** New project or update to an existing project (which one?), plus date/year.
     2. **Exact Tech Stack:** Languages, frameworks, APIs, or tools to list.
     3. **What You Built / Changed:** The specific feature, system, or milestone to highlight.
     4. **Proof / Concrete Output:** Real numbers, test results, latency/accuracy gains, or a concrete deliverable (NEVER invent metrics).
     5. **Link (optional):** Live URL or GitHub repo to include (or confirm none).
     6. **Specific Emphasis:** Any exact keyword, phrasing, or angle to emphasize (e.g., AI/Automation vs. Backend).
   - **Fast-path exception:** For trivial non-project updates where all facts are already unambiguous (e.g., "Update German from B2 to C1", "Change phone number", "Update semester to 4th semester"), skip the questionnaire and apply the edit directly.

4. **Bilingual synchronization:**
   - Keep `en` and `de` entries strictly synchronized on every edit.
   - Read [references/de_glossary.md](references/de_glossary.md) before writing or editing German entries so terminology, Nominalstil phrasing, dates (`MM/YYYY -- heute`), and CEFR levels read like a native German IT CV.
   - Use Markdown backticks inside YAML strings (e.g., `` `github.com/user/repo` ``) for monospace URLs or code; `build_cv.py` converts them safely to `\texttt{...}` and escapes all LaTeX special characters.

5. **Strict "One-In, One-Out" 1-Page Budget:**
   - Both English and German PDFs MUST stay strictly **1 page**.
   - NEVER shrink font sizes, crush `\baselinestretch`, or alter page margins in `assets/cv_template.tex` to squeeze overflow onto page 1.
   - Whenever `build_cv.py` reports **OVERFLOW (>1 page)** (exit code `2`) in either language, follow this exact recovery sequence:
     1. **Tighten pass (once):** Tighten wordiness in the overflowing language in `master_cv.yaml` without dropping any factual details or metrics, then re-run `build_cv.py` once.
     2. **Hard stop & One-In, One-Out recommendation:** If either PDF still exceeds 1 page, **STOP** immediately. Do NOT silently delete bullets or archive projects. Present a concrete recommendation containing BOTH:
        - The exact **1 to 2 weakest or most redundant bullets** quoted from existing projects that could be trimmed, AND
        - The **specific older or lowest-impact project** to archive (`active: false` in `master_cv.yaml`, never deleted), with a 1-line reason why.
     3. **Apply user choice & re-verify:** Wait for the user to choose which bullet(s) to trim or which project to archive, apply the choice in `master_cv.yaml`, and re-run `build_cv.py` until both `cv_en.pdf` and `cv_de.pdf` report `1 page (PASS)`.

## Step-by-Step Workflow

1. **Resolve private paths:**
   - Check `CLAUDE.local.md` for `CV_YAML_PATH` and `CV_OUTPUT_DIR`. Default to `context/cv/master_cv.yaml` and `context/cv/output/`.
2. **Apply User-Input Gate (if project addition or achievement update):**
   - If any of the 6 project details above are missing, ask in ONE short numbered message and wait for the user's reply before editing `master_cv.yaml`.
   - If the request is a trivial unambiguous non-project update, proceed immediately.
3. **Read references and YAML:**
   - Read [references/de_glossary.md](references/de_glossary.md) when adding or modifying German text.
   - Read `master_cv.yaml` to inspect active items, archived items, and skills.
4. **Apply surgical YAML edits:**
   - Edit ONLY the affected entries in `master_cv.yaml` (both `en` and `de`).
   - Use `active: true` or `active: false` to include or archive projects, experience, or skill rows without deleting them.
5. **Run the deterministic builder:**
   ```bash
   python .agents/skills/latex-cv-updater/scripts/build_cv.py --input context/cv/master_cv.yaml --output-dir context/cv/output --lang both
   ```
   - Useful flags:
     - `--lang en` or `--lang de` to build a single language (default: `both`).
     - `--tex-only` to generate `.tex` files without invoking `pdflatex`.
     - `--require-pdf` to fail if `pdflatex` is unavailable.
     - `--keep-aux` to preserve `.log`/`.aux` files when debugging LaTeX errors.
6. **Verify output and enforce 1-page gate:**
   - Inspect the `BUILD SUMMARY` printed by `build_cv.py`.
   - If both `cv_en.pdf` and `cv_de.pdf` show `1 page (PASS)`, report the summary and file paths.
   - If exit code `2` (`OVERFLOW`) occurs, execute the **Strict "One-In, One-Out" 1-Page Budget** sequence above until both PDFs pass.

## Supporting Files

- `scripts/build_cv.py`: Deterministic YAML -> Jinja2 `.tex` -> `pdflatex` compiler + strict 1-page verifier and `BUILD SUMMARY` reporter.
- `assets/cv_template.tex`: ATS-friendly 1-page A4 LaTeX Jinja2 template (`<< >>` / `<% %>` delimiters).
- `assets/master_cv.example.yaml`: Shareable dummy student CV showing the exact YAML schema and `active: false` archiving pattern.
- `references/de_glossary.md`: German IT and student CV terminology, Nominalstil guidelines, and CEFR rules.
