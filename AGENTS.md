# AGENTS.md

Guidelines for coding agents for this repo. This is an exploration repo: no CI, no PRs, no releases.

## Rules

### Git

- **Commit only on request**: Do not commit or push unless the user explicitly asks.
- **Commit title format**: `emoji [scope] The main change` — example: `✨ [colab] Add paper boat render scripts`.
- **No agent trailers**: Do not add agent trailers to commits (`Made-with:`, `Co-Authored-By: Claude`, Cursor, etc.). Message body only when it adds real context.

### Code & Architecture

- **Simplicity first**: Keep everything from design to code as simple as possible. Avoid speculative over-engineering.
- **File size limit**: Keep each agent-authored file under 5,000 tokens (bytes ÷ 4). Lockfiles and generated code sit outside this limit. Split a file that would cross it by responsibility: one module per concern, helpers and types in a sibling file, and a one-line pointer in the original naming the new path.

### Files & Layout

- **Directory convention**: `docs/` for documentation, `experiments/<name>/` for one experiment's scripts (one directory per experiment), `notebooks/` for `.ipynb` only, `outputs/` for downloaded artifacts such as mp4 (gitignored), `scripts/` for tooling called by mise.
- **Notebooks live in `notebooks/`**: Every `.ipynb` file (authored or exported, e.g. `colab log -o`) must be saved under `notebooks/`, never in the repo root.
- **Who runs what**: Agents operate Colab directly with the `colab` CLI (see the `colab-operator` skill). Manual operations go through `mise run <task>`; agents do not depend on mise tasks.

### Agent Behavior & Formatting

- **Clarify before assuming**: If something is unclear, ask questions.
- **Table alignment**: Markdown tables must be auto-aligned (pad columns so pipes line up).
