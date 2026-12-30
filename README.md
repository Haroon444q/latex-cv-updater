<img width="717" height="848" alt="Screenshot 2026-12-30 193441" src="https://github.com/user-attachments/assets/64d3dab2-fc86-4b14-aac0-9ecf33e8018f" />
# latex-cv-updater

An open-source **Agent Skill (`SKILL.md`)** you add to **Claude Code, Antigravity, Cursor, Codex, or Gemini CLI** to keep your **English + German LaTeX CV** updated whenever you finish a project, add a skill, or pass a language exam—**without burning tokens or breaking your layout each time.**

<img width="717" height="848" alt="Screenshot 2026-12-30 193441" src="https://github.com/user-attachments/assets/82e40fc4-30a0-4768-a1f2-7601a69315c3" />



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
```

---

## What It Handles Automatically

- **Bilingual Sync (English + Natural German):** Produces idiomatic German *Lebenslauf* phrasing (*Nominalstil*), preserves standard English IT terminology (`API`, `Docker`, `TypeScript`, `REST`), and enforces CEFR levels (`A2`–`C2`).
- **Mandatory Input Gate for Projects:** Before writing a new project or achievement, the agent asks for your real tech stack, deliverable, and proof in one short numbered message—never inventing numbers or percentages.
- **Strict 1-Page Budget ("One-In, One-Out"):** German text naturally runs 15–25% longer than English. If either compiled PDF overflows to page 2, `build_cv.py` flags it; the agent tightens wording first and, if it still overflows, proposes which older project to archive (`active: false`, never deleted) instead of shrinking fonts.
- **Works With or Without Local LaTeX:** Compiles PDFs locally if MiKTeX or TeX Live is installed, and falls back cleanly to generating Overleaf-ready `cv_en.tex` and `cv_de.tex` files if not.

---

## Prerequisites

- **Python 3.9+** with `pyyaml` and `jinja2`:
  ```bash
  pip install pyyaml jinja2
  ```
- **Optional (for local PDF compilation & automatic 1-page verification):**
  - **Windows:** `winget install MiKTeX.MiKTeX` *(open MiKTeX Console once → Settings → set "Install missing packages on-the-fly" to **Always**)*
  - **macOS:** `brew install --cask mactex-no-gui`
  - **Linux:** `sudo apt install texlive-latex-base texlive-latex-extra texlive-lang-german`

*(No local TeX installed? Skip this—the script still outputs clean `cv_en.tex` and `cv_de.tex` files ready to drop into Overleaf.)*

---

## Installation

Built on the open [Agent Skills](https://agentskills.io) standard—drop the exact same folder into your preferred coding agent or Claude app.

| Tool | Fast Install (Skills CLI) | Manual Install |
|---|---|---|
| **Claude Code** | `npx skills add Haroon444q/latex-cv-updater -a claude-code` | Copy `skills/latex-cv-updater/` to `.claude/skills/` |
| **Google Antigravity** | `npx skills add Haroon444q/latex-cv-updater -a antigravity` | Copy `skills/latex-cv-updater/` to `.agents/skills/` |
| **Cursor** | `npx skills add Haroon444q/latex-cv-updater -a cursor` | Copy `skills/latex-cv-updater/` to `.agents/skills/` |
| **Codex CLI** | `npx skills add Haroon444q/latex-cv-updater -a codex` | Copy `skills/latex-cv-updater/` to `.agents/skills/` |
| **Gemini CLI** | `npx skills add Haroon444q/latex-cv-updater -a gemini-cli` | Copy `skills/latex-cv-updater/` to `.agents/skills/` |
| **Claude.ai (Web / Desktop)** | *No CLI needed* | Enable **Code execution** in *Settings → Capabilities*, then upload `latex-cv-updater.zip` from [Releases](https://github.com/Haroon444q/latex-cv-updater/releases) under **Customize → Skills** |

Start a new chat after installing so your agent discovers the skill.

---

## Quick Start

### 1. First-time setup
Open a new chat in your workspace and say:
> *"Set up my bilingual CV using latex-cv-updater. Here is my current CV: [paste or attach your CV]"*

The skill copies `assets/master_cv.example.yaml` into your personal workspace folder, seeds your English and German entries, and outputs compiled files into `./cv_output/` (or your custom path configured in `CLAUDE.local.md`).

### 2. Everyday updates
- **Micro-update (fast path, minimal tokens):** *"I passed Goethe C1 German and added Docker to my skills."*
- **Project achievement (triggers 1-turn fact check):** *"Update my Otty project with a new achievement."*
- **Direct manual rebuild (0 tokens):**
  ```bash
  python skills/latex-cv-updater/scripts/build_cv.py \
    --input data/master_cv.yaml \
    --output cv_output \
    --lang both
  ```

---

## Privacy Note

Keep your personal `master_cv.yaml` and compiled PDFs **outside** the skill folder and listed in `.gitignore` so your contact details are never committed to a public repository.

---

## License

Released under the [MIT License](LICENSE). Built by [Mohamed Haroun Ekridih](https://github.com/Haroon444q).
