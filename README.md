# latex-cv-updater

A bilingual (**English + German**) LaTeX CV updater built as a reusable **Agent Skill** (`SKILL.md`).

Instead of paying an LLM to rewrite 150 lines of raw LaTeX every time you finish a project or pass a language exam—which wastes tokens, breaks brackets, and lets German text silently overflow to page 2—this skill separates **probabilistic drafting** from **deterministic compilation**.

![Bilingual Dummy CV Preview](docs/preview.png)

---

## How It Works

```text
Casual update ("Add my Docker project" / "Bump German to C1")
        │
        ▼
  [ SKILL.md ]  ──► Asks for real facts first (no invented metrics)
        │           Applies surgical EN + DE edits to 1 YAML file
        ▼
  master_cv.yaml (Single Source of Truth — private, never in skill folder)
        │
        ▼
  [ build_cv.py ] (0 tokens — Python + Jinja2 + pdflatex)
        │           Escapes LaTeX chars, switches babel (english / ngerman)
        ▼
  cv_en.pdf (1 page) + cv_de.pdf (1 page)
        │
        └── If either PDF hits 2 pages ──► Triggers One-In, One-Out gate
update your latex cv like a pro
