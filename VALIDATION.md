# Validation — public starter v0.1.0

Executed on 2026-12-28 with Python 3.12.5, pypdf 7.3.1 and MCP 1.19.0.

- **7/7 unit tests passed** (PDF text evidence; blank-page detection; content deduplication; checkpoint persistence; evidence mismatch rejection; multi-source merge and card drafting; deterministic method input/output).
- **Offline end-to-end demonstration passed:** one synthetic paper, one evidence-linked candidate; three numeric observations and one missing value, mean 4, median 4, sample SD 2. No paid endpoint or actual research-group data.
- **MCP transport smoke passed:** actual stdio initialization, ten tools discovered, successful indexing, progress query and registered calculation with mean 4.
- Model extraction with a live endpoint, installed DSH CLI integration, OCR, figure interpretation, semantic retrieval and scientific benchmarks were **not** validated in this public release. DSH and generic MCP configuration examples are supplied for adaptation. Candidate methods are not automatically admitted as validated tools.

Reproduce via README commands. The bundled paper and CSV are synthetic teaching fixtures. No private paper content, credentials, database or server paths are included.
