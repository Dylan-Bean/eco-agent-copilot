# Architecture & extension guide

## Build and use knowledge

| Layer | Implemented | Extension |
|---|---|---|
| Input | Local PDF/text intake, stable content hash | OCR, figures, tables, DOI/metadata linking |
| Extraction | Model JSON or MCP-controlled human/model reading, quote validation | Full-paper synthesis, visual evidence, reviewer rubric |
| Knowledge | SQLite pages and records, candidate variants and sources | Embedding/hybrid retrieval, synonym reconciliation |
| Method library | Candidate distinct from executable; one validated sample | Method cards, independently tested R/Python/Nextflow tools |
| Execution | Explicit Python registry; file input contract | Domain pipeline templates, isolated execution, checkpoints |
| Host | StdIO MCP, DSH patch example | DSH/host-managed orchestration; LangGraph scientific DAG |
| Review | Tool receipt and stated limitations | Scientific checks, benchmark/rubric, feedback-driven updates |

## Reusable workflow contract
Describe research question, input data type and study design. A template is a dependency graph of registered methods, not a fixed universal pipeline. Validate inputs at each edge; record outputs and tool receipts; re-run only failed dependent tasks. For example, a data-science project can use data validation → descriptive statistics → comparison model → plot → interpretation. Different scientific questions select different workflows.

## Adding a method
1. Use evidence-linked candidates from the library, cross-check source and license.
2. Consolidate variants while preserving provenance and selection checks.
3. Create the method-card contract from the provided JSON template. Document missing prerequisites.
4. Write a function with structured inputs and returns; include input/output checks, independent reference tests, and any environment dependencies.
5. Register and expose it only after tests and scientific review. For new input types extend the dispatcher, or create a typed dedicated MCP tool. Do not run model-proposed code without inspection and sandboxing.
6. Log result, method version and input provenance. Promote improvements only after regression and scientific validation.

This starter supplies the local data layer, a transparent minimal retrieval/routing example, and a tested callable. Scientific knowledge, method implementations, upstream databases and any research-group materials must be provided by the user. The private research system uses a richer workflow, but this release does not claim production parity.
