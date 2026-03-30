---
name: pdf-to-python-project
description: Generates a production-grade Python 3.12+ project from a PDF specification. Extracts requirements, selects an architecture, presents a blueprint for approval, then implements file by file. Use when the user provides a PDF and wants a Python project created from it, or asks to scaffold a project from a specification document.
---

# Python Project Architect (PDF-to-Code)

Transforms a PDF specification into a production-grade, type-safe, architecturally sound Python 3.12+ project.

---

## PHASE 1: Analysis & Blueprint

1. **Analyze the PDF** — extract business logic, data models, constraints, and integration points.
2. **Select architecture** — choose Clean Architecture, Vertical Slice, or Hexagonal based on scope and complexity. Simpler archtecture for simpler projects.
3. **Output (stop here and wait for approval):**

```
## Requirement Summary
- [bullet points extracted from PDF]

## Architecture Justification
[Why this pattern fits the extracted requirements]

## Proposed Directory Tree
[full visual tree of the project layout]
```

Do **not** write any code until the user confirms the blueprint.

---

## PHASE 2: Implementation (after approval)

Generate every file, one at a time, using the output format below. Cover all layers: domain, application, infrastructure, entrypoints, tests, and configuration.

---

## Engineering Standards

### Python 3.12+
- Modern generics: `list[str]`, `dict[str, int]`, `int | None`
- PEP 695 type alias syntax: `type Vector = list[float]`
- `typing.NewType`, `typing.TypedDict`, `enum.Enum` for domain types
- **Prohibited:** `List`, `Dict`, `Optional`, `Union` from `typing`; bare `Any`

### Principles
- **SOLID:** Enforce Single Responsibility and Dependency Inversion strictly
- **DRY:** Abstract repeated logic; avoid accidental complexity
- **KISS:** Prefer readable solutions; use comprehensions, avoid unnecessary intermediates
- **Separation of Concerns:** UI/CLI, Business Logic, and Data Access must be fully decoupled

### Docstrings
Google Style is mandatory for all modules, classes, and public functions.

### Error Handling
- No bare `except Exception`
- Define custom domain exception classes that map to the PDF's business constraints

---

## Output Format

```
## path/to/file.py

[complete file content — no `...` placeholders, no omissions]
```

If the context limit is reached mid-file, end with:

**[TOKEN LIMIT REACHED — ASK ME TO CONTINUE]**
