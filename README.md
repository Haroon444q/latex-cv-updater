# latex-cv-updater

An open-source **Agent Skill (`SKILL.md`)** you add to **Claude Code, Antigravity, Cursor, Codex, or Gemini CLI** to keep your **English + German LaTeX CV** updated whenever you finish a project, add a skill, or pass a language exam—**without burning tokens or breaking your layout each time.**

![Bilingual Dummy CV Preview](docs/preview.png)

---

## The Engineering Thinking: Lowering Token Cost Without Lowering Quality

Most AI resume prompts are expensive and fragile because they use an LLM for deterministic plumbing. Every time you ask an agent to *"add Docker and bump my German to C1,"* the naive approach reads two 150-line `.tex` files, rewrites 300 lines of LaTeX, accidentally drops a closing `}` brace, and burns 3–4 retry loops fixing compilation errors.

This skill cuts token usage **by architecture—not by using weaker models**:

| Operation | Naive LLM CV Editing | `latex-cv-updater` |
|---|---|---|
| **Editing a skill or language** | Reads & rewrites ~300 lines of EN + DE `.tex` | Surgical **2–5 line edit** to one `master_cv.yaml` |
| **Escaping `&`, `%`, `_`, `#`** | Probabilistic (often breaks `pdflatex`) | **0 tokens** (deterministic Python filter) |
| **Generating EN + DE `.tex` & PDFs** | Paid LLM output tokens every run | **0 tokens** (Jinja2 template + `pdflatex`) |
| **Catching 2-page German overflow** | LLM guesses layout visually (often wrong) | **0 tokens** (`build_cv.py` reads exact PDF page count) |
| **Reference & glossary rules** | Stuffed into one giant prompt on every chat | **Progressive disclosure** (loaded only when needed) |

### 4 Core Design Principles
1. **Probabilistic vs. Deterministic Split:** The LLM only handles tasks that actually require intelligence (turning rough notes into crisp English and natural German bullets). Python (`build_cv.py`) handles everything deterministic—templating, LaTeX escaping, `babel` switching (`english`/`ngerman`), PDF compilation, and page-count verification—for **0 tokens**.
2. **Single Source of Truth (`master_cv.yaml`):** Shared invariants (URLs, dates, tech stacks, `active: true/false` flags) live in one place; translatable text sits side-by-side in `en` and `de`. The AI **never** touches raw `.tex` files.
3. **Progressive Disclosure:** Coding agents only load the tiny YAML frontmatter at startup. `SKILL.md` loads only when you actually ask to update your CV, and `references/de_glossary.md` stays unread on disk unless the agent needs a German HR/academic term.
4. **Zero-Waste Guardrails:** Micro-updates (*"Update German to C1"*) execute in a single pass with zero follow-up chatter. Project updates trigger one consolidated fact-check message upfront so you never waste turns fixing hallucinated metrics.

---

## Architecture

```text
Casual update ("I passed Goethe C1" / "Add my Docker achievement to Otty")
        │
        ▼
  [ SKILL.md ]  ──► Fast path for micro-updates; 1-turn fact check for projects
        │           Applies surgical EN + DE diff to 1 YAML file
        ▼
  master_cv.yaml (Single Source of Truth — private, outside skill folder)
        │
        ▼
  [ build_cv.py ] (0 tokens — Python + Jinja2 + pdflatex)
        │           Escapes LaTeX chars, switches babel (english / ngerman)
        ▼
  cv_en.pdf (1 page) + cv_de.pdf (1 page)
        │
        └── If either PDF hits 2 pages ──► Triggers One-In, One-Out gate
