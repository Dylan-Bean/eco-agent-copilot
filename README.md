# Eco-Agent Copilot · Domain Research Agent Starter

**Paper-to-knowledge-to-method-to-tool**: a local-first, reusable scaffold for building a scientific/domain-specialized agent on top of DeepSeek Harness (DSH), or any MCP-compatible host.

> Public starter v0.1.0. The full lab research system is under ongoing development. This repository is a deliberately portable implementation of its architecture; it contains no lab papers, private extracted knowledge, credentials or internal server configuration. It is not a claim that arbitrary papers can be converted into validated scientific code without review.

**中文简介：** 把自己的领域论文放进本地 `workspace/papers/`，让 DSH 或其他支持 MCP 的 Agent 按论文阅读、提取概念与方法、去重归类、生成方法卡草案，再逐项封装和独立验证为可调用工具。以后用这些工具结合科研问题、数据和设计进行分析。这里是通用开放范式，不含任何课题组资料。[开箱流程与 Agent 任务说明](DOMAIN_BUILDER.md)。

## Why

Researchers repeatedly spend time identifying suitable methods, checking data assumptions, implementing analysis, and interpreting results. A general LLM can help, but its calculations and citations may not be reproducible. Eco-Agent separates **model reasoning** from **deterministic execution** and captures source-grounded method knowledge as reusable contracts.

```mermaid
flowchart LR
   P[Your domain papers] --> I[Local PDF ingestion]
   I --> E[LLM / DSH evidence extraction]
   E --> K[(Knowledge & evidence)]
   K --> C[Merge method candidates]
   C --> V[Source, input contract, independent validation]
   V --> R[(Registered methods)]
   Q[Research question + raw data] --> H[DSH / MCP host]
   K --> H
   R --> H
   H --> T[Deterministic execution]
   T --> A[Scientific audit + report]
   A -. feedback .-> C
```

### What's runnable in this version

- Local PDF/text indexing, SHA-256 deduplication, page-level extraction checkpoints, explicit OCR gaps.
- A configurable chat-completions-compatible LLM endpoint **or** an MCP host that reads pages and records structured evidence itself.
- Narrative, concepts, method candidates and exact page quotes; simple normalized-name merging and transparent lexical search. Semantic deduplication, OCR and visual figure interpretation require further work.
- One independently testable deterministic CSV summary-statistics tool, demonstrating the method contract, registration, execution and receipt. Extend the registry for your domain.
- A real stdio MCP server with ten tools for document intake, extraction, candidate/search and method execution. DSH configuration example follows the MCP client convention used in the research system; compatibility depends on the installed DSH version.
- No bundled model weights; no training/fine-tuning claim; no paid API is needed for the synthetic demo.

## Quick start

Python 3.11+ (Windows, Linux, macOS). Clone or download ZIP.

```bash
git clone https://github.com/Dylan-Bean/eco-agent-copilot.git
cd eco-agent-copilot
python -m venv .venv
# Activate .venv (Windows: .venv\Scripts\Activate.ps1; Unix: source .venv/bin/activate)
python -m pip install -e .
python -m examples.offline_demo
python -m unittest discover -s tests -p "test_*.py"
python -m tests.mcp_smoke
```

The demo uses a **synthetic** paper and prewritten extraction (not a live LLM result). Expected result: one completed paper record, one candidate, and mean 4 over three observations (one missing).

### 1. Bring your papers

Create `workspace/papers/` and place your authorized PDFs or UTF-8 text files there. Put your analysis CSVs under `workspace/data/`. These paths and the SQLite database are ignored by Git.

```bash
eco-agent index
eco-agent status
eco-agent pending
```

### 2. Understand papers and build a candidate library

Option A: connect a model of your choice through a local OpenAI-compatible chat-completions endpoint. The model must support reliable JSON output. Use your own endpoint and model identifier:

```bash
eco-agent learn --endpoint http://127.0.0.1:11434/v1 --model YOUR_LOCAL_MODEL --limit 10
eco-agent status
eco-agent concepts
eco-agent candidates
eco-agent draft-card summary_statistics
eco-agent search "community diversity"
```

Run again to resume unprocessed pages; successful pages persist. The default is local-only. For a remote endpoint use `--allow-remote` only after checking the material may be sent to that provider; if needed set `ECO_LLM_API_KEY` in your shell (never commit it). No external endpoint or paid credentials are supplied. Page quotes are checked against page text, **not** proof of scientific correctness. Context-dependent methods, supplements, tables, and scanned pages need additional review. The optional model path has not been benchmarked against live providers.

Option B: use DSH as the single model/controller with the MCP server. Index first, call `pending_pages`, read and interpret the full paper context via `read_page`, then call `record_page` per page using the following payload:

```json
{
  "narrative": "Research question -> study design -> observations -> interpretation",
  "concepts": [{"name":"...", "summary":"...", "quote":"Verbatim source-page evidence"}],
  "methods": [{"name":"...", "summary":"...", "quote":"Verbatim source-page evidence",
               "inputs":"...", "checks":"...", "outputs":"..."}]
}
```

Quotes must occur in the page text; blank/scanned pages remain pending. Keep claims tied to their original sources and distinguish candidate evidence from confirmed methods.

### 3. Convert candidates into reusable tools

The method library is domain-agnostic. Generate a source-linked draft with `eco-agent draft-card METHOD_ID` or the `draft_method_card` MCP tool. Review candidates and merge synonyms; document selection conditions, input schema, output schema, assumptions, reference/source license, and failure cases using [method-card.json](examples/method-card.json). Implement a portable Python/R wrapper; verify against independent fixtures or published reference values. Explicitly register only verified callables in [methods.py](eco_agent/methods.py). Never automatically execute arbitrary code from a paper or a model. A registered method is still not blanket scientific endorsement; data/design must satisfy its contract.

```bash
eco-agent cards
# Copy examples/example_data.csv into workspace/data first.
eco-agent run summary_statistics example_data.csv value
```

### 4. Integrate with your agent

Run the MCP server in stdio mode: `python -m eco_agent.mcp_server`.
Use [generic MCP config](examples/mcp-config.json) with an absolute workspace path and your venv's Python executable. For DSH, adapt [DSH MCP patch](examples/dsh-mcp.patch.yaml), set ECO_WORKSPACE and ECO_MCP_PYTHON; keep DSH as the main controller. Example launch (adapt the configured profile and environment variables to your DSH installation):

```bash
export ECO_WORKSPACE="$PWD/workspace"
export ECO_MCP_PYTHON="$PWD/.venv/bin/python"
dsh --profile YOUR_PROFILE --patch examples/dsh-mcp.patch.yaml
```

Use the environment-variable equivalents on Windows. Then give your host the [domain-builder prompt](DOMAIN_BUILDER.md). The MCP server does not replace DSH, run an LLM or orchestrate the whole research process itself. The real stdio integration is tested independently, not the installed DSH CLI.

The contract is portable to other MCP clients; a downstream LangGraph workflow can manage specific dependency-aware analyses without adding a competing primary coordinator.

## Design principles

1. **Build knowledge**: paper → evidence and narrative → concepts → candidate methods → validated method contracts.
2. **Use knowledge**: question → clarify design/data → select registered methods → execute → review outputs and report provenance.
3. **Task dependencies**: related tasks and a single paper's context stay together; independent papers can be parallelized by the host; merge after extraction. SQLite stores checkpoints.
4. **Data sovereignty**: local by default; model provider selected by the user; private data and logs excluded from the public repository.
5. **Data, evaluation, attribution, improvement**: instrument failure cases and test improvements on separate data before replacing validated methods. Feedback/RLHF and large corpus evaluation are roadmap items, not shipped capabilities.
6. **General agent, domain enrichment**: DSH can answer broadly, while the local knowledge and registered tools improve domain-specific work.

## Release scope

See [architecture and extension guide](ARCHITECTURE.md) and [validation](VALIDATION.md). The public starter is designed to be adapted by any research group, including non-ecology fields. The private Eco-Agent Copilot research system continues its separate corpus distillation and method-library development. No private files were used as examples.

**Relationship to DSH:** independent domain-specialization framework; DeepSeek Harness remains the conversational runtime. Not affiliated with or maintained by DeepSeek.

## License

MIT for the original starter code. Third-party libraries/tools, papers and newly integrated algorithms retain their own licenses.
