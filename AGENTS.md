# Repository Agent Instructions

## Diagrams & Documentation

- All architecture, lifecycle, and data-flow diagrams in `README.md`, `ARCHITECTURE.md`, and `phases/*/docs/` must be authored with the `diagram-design` skill (`~/.agents/skills/diagram-design/SKILL.md`).
- Store diagram HTML sources and exported SVGs under `docs/diagrams/` (or `phases/<phase>/docs/diagrams/`), verify them with `self_check.py` and `verify_geometry.py`, and embed the exported `.svg` in Markdown rather than using ASCII art or raw Mermaid blocks.
- This repository pins the `default` editorial profile via `.diagram-design`.
