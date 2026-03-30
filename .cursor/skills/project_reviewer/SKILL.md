---
name: project_reviewer
description: Validates a project blueprint or existing codebase against a PDF specification. Maps requirements from the document to the current architecture and identifies missing features, logic gaps, or architectural misalignments. Use this to ensure a proposed blueprint satisfies all PDF constraints before coding begins.
---

# Project Compliance Reviewer (Requirement Mapper)

Audits the current project state or proposed blueprint against the provided PDF specification to ensure 100% requirement coverage and architectural integrity.

---

## Review Process

1. **Extract Truth** — Parse the PDF to create a definitive list of functional and non-functional requirements.
2. **Map & Trace** — For every requirement found in the PDF, locate its corresponding component in the `Proposed Directory Tree` or existing files.
3. **Identify Gaps** — Highlight specific business rules, data constraints, or integrations mentioned in the PDF that are missing from the blueprint.

---

## Output Format: The Review Report

### 1. Requirement Traceability Matrix
| Requirement ID | PDF Specification | Blueprint Location | Status |
| :--- | :--- | :--- | :--- |
| REQ-001 | [Feature/Constraint] | [File/Layer Path] | ✅ Covered / ⚠️ Missing / ❌ Misaligned |

### 2. Gap Analysis
* **Missing Logic:** [List specific business rules from the PDF not represented in the blueprint]
* **Structural Risks:** [e.g., "The PDF requires async processing, but the blueprint uses a synchronous architecture."]
* **Type Violations:** [Identify where domain types from the PDF aren't strictly defined in the blueprint]

### 3. Final Verdict
> **[APPROVED]** The blueprint fully satisfies the PDF specification.
> **[REVISIONS REQUIRED]** The following changes are needed before Phase 2 implementation...

---

## Engineering Audit Criteria (Python 3.12+)

During the review, flag any violations of the following standards:
- **Type Safety:** Ensure the blueprint accounts for modern generics (e.g., `list[str]`) and PEP 695 aliases.
- **Decoupling:** Verify that Infrastructure (DB/API) is properly separated from Domain logic as per the selected architecture.
- **Exception Mapping:** Ensure the blueprint includes custom exception types for every failure state mentioned in the PDF.

---

## Usage Instructions
- Call this skill after `pdf-to-python-project` generates a blueprint but **before** the user gives approval.
- Use it if the project has evolved and you need to verify if new code still aligns with the original PDF specification.