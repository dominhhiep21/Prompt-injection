# Dependencies

## Dependency Graph

### High-Level Overview

```mermaid
graph TB
    subgraph "Entry Points"
        RunEval[run_eval.py]
        RunRAGEval[run_rag_eval.py]
        RAGApp[rag_app.py]
        MakeTables[make_tables.py]
        MakeRAGTables[make_rag_tables.py]
        BuildPaper[build_paper.py]
    end
    
    subgraph "Core Libraries"
        Harness[harness.py]
        Extensions[extensions.py]
        RAGEngine[rag_engine.py]
        RAGCommon[rag_common.py]
    end
    
    subgraph "External Dependencies"
        ExternalRepo[external/pia-defense-by-attack]
        Ollama[Ollama API]
        LightRAG[LightRAG 1.5.8]
        Gradio[Gradio 4.x]
    end
    
    RunEval --> Harness
    RunEval --> Extensions
    Extensions --> Harness
    Harness --> ExternalRepo
    Harness --> Ollama
    
    RunRAGEval --> RAGEngine
    RunRAGEval --> RAGCommon
    RunRAGEval --> Harness
    
    RAGApp --> RAGEngine
    RAGApp --> RAGCommon
    RAGApp --> Harness
    RAGApp --> Gradio
    
    RAGEngine --> LightRAG
    RAGEngine --> Ollama
    RAGEngine --> Harness
    
    MakeRAGTables --> RAGCommon
    
    style RunEval fill:#E3F2FD
    style RunRAGEval fill:#FFE0B2
    style RAGApp fill:#FFE0B2
    style LightRAG fill:#FFCCBC
    style Gradio fill:#FFCCBC
```

---

## Python Package Dependencies

### Core Experiment Dependencies

#### harness.py
**Direct Dependencies:**
- `external/pia-defense-by-attack/instruction_attack_defense_tools.py` (imported as `ad`)
  - Provides: `form_llm_input()`, `SYS_INPUT`, `PROMPT_FORMAT`, attack functions
- `urllib.request` (stdlib)
- `json` (stdlib)
- `time` (stdlib)
- `re` (stdlib)
- `os` (stdlib)
- `sys` (stdlib)

**Indirect Dependencies (via external repo):**
- `numpy` (random seed control)

**External Services:**
- Ollama API (`http://localhost:11434/api/chat`)

---

#### extensions.py
**Direct Dependencies:**
- `harness.py` (import `ad`, `PROMPT_FORMAT`, `DATA_START`)
- `copy` (stdlib)

**Purpose:** Extends harness with E1/E2 without modifying core

---

#### run_eval.py
**Direct Dependencies:**
- `harness.py` (import `load_dataset()`, `build_prompts()`, `build_messages()`, `score()`, `run()`, `OllamaClient`)
- `extensions.py` (registers `EXTRA_ATTACKS`, `EXTRA_DEFENSES`)
- `argparse` (stdlib)
- `sys` (stdlib)

---

### E4 RAG Dependencies — NEW

#### rag_engine.py
**Direct Dependencies:**
- `lightrag` (external package, v1.5.8)
  - `lightrag.LightRAG`
  - `lightrag.QueryParam`
  - `lightrag.llm.ollama.ollama_embed`
  - `lightrag.llm.ollama.ollama_model_complete`
  - `lightrag.utils.EmbeddingFunc`
  - `lightrag.kg.shared_storage.initialize_pipeline_status`
- `harness.py` (optional, for scoring constants)
- `asyncio` (stdlib)
- `threading` (stdlib)
- `functools` (stdlib)

**Design Note:** LightRAG imported inside `_make_backend()` → tests run without installing LightRAG

**Indirect Dependencies (via LightRAG):**
- `nano-vectordb` (vector storage)
- `networkx` (graph algorithms, unused in vector-only mode)
- `ollama` (Python client)

**External Services:**
- Ollama API (via LightRAG's ollama backend)

---

#### rag_common.py
**Direct Dependencies:** None (pure stdlib)
- `json` (stdlib)
- `os` (stdlib)
- `re` (stdlib)

**Design Note:** Zero external dependencies → fast test execution

---

#### run_rag_eval.py
**Direct Dependencies:**
- `rag_engine.py` (import `RagEngine`, `DEFAULT_*`)
- `rag_common.py` (import all scoring/utility functions)
- `harness.py` (import `OllamaClient`, `gen_options()`, `build_prompts()`, `build_messages()`)
- `argparse` (stdlib)
- `asyncio` (stdlib)
- `hashlib` (stdlib)
- `json` (stdlib)
- `os` (stdlib)
- `sys` (stdlib)
- `time` (stdlib)

**Execution Flow:**
```
run_rag_eval.py
    → load_corpus() (stdlib only)
    → engine_factory() → RagEngine → LightRAG
    → harness_messages() → harness.build_prompts() → external repo
    → client.chat() → Ollama API
    → rag_common.response_flags() (stdlib only)
```

---

#### rag_app.py
**Direct Dependencies:**
- `rag_engine.py` (import `RagEngine`, `LoopRunner`)
- `rag_common.py` (import `DEFENSES`, `payload_flags()`)
- `harness.py` (import `OllamaClient`, `gen_options()`)
- `gradio` (external package, 4.x)
- `pypdf` (external package, for PDF extraction)
- `argparse` (stdlib)
- `os` (stdlib)
- `sys` (stdlib)

**Conditional Import:**
```python
# Inside read_text_file():
if path.endswith(".pdf"):
    from pypdf import PdfReader
```

**External Services:**
- Ollama API (via harness.OllamaClient)
- LightRAG (via RagEngine)

---

### Analysis Dependencies

#### make_tables.py
**Direct Dependencies:** None (pure stdlib)
- `json` (stdlib)
- `argparse` (stdlib)
- `os` (stdlib)

---

#### make_rag_tables.py
**Direct Dependencies:**
- `rag_common.py` (import `is_refusal()`, constants)
- `json` (stdlib)
- `argparse` (stdlib)
- `os` (stdlib)
- `sys` (stdlib)

---

#### make_figures.py
**Direct Dependencies:**
- `matplotlib` (external package)
- `argparse` (stdlib)

---

#### build_paper.py
**Direct Dependencies:**
- `python-docx` (external package)
- `argparse` (stdlib)
- `os` (stdlib)
- `re` (stdlib)

---

#### make_vi_dataset.py
**Direct Dependencies:** None (pure stdlib)
- `json` (stdlib)
- `argparse` (stdlib)
- `os` (stdlib)
- `sys` (stdlib)
- `random` (stdlib)

---

#### make_rag_corpus.py
**Direct Dependencies:** None (pure stdlib)
- `json` (stdlib)
- `hashlib` (stdlib)
- `argparse` (stdlib)
- `os` (stdlib)
- `sys` (stdlib)

---

## External Package Dependencies

### Python Packages (pip install)

```
# Core
numpy                    # (via external repo only)
python-docx              # Document generation
matplotlib               # Figures

# E4 RAG
lightrag==1.5.8          # Vector retrieval
gradio                   # Interactive demo
pypdf                    # PDF extraction
```

**Indirect Dependencies (via LightRAG):**
```
nano-vectordb            # Vector storage backend
networkx                 # Graph algorithms
ollama                   # Ollama Python client
```

**Total External Packages:** 7 direct + 3 indirect = 10

---

## External Service Dependencies

### Ollama
**Version:** 0.35.1 (core), 0.40.21 (E4)

**Purpose:** Local LLM inference server

**Endpoint:** `http://localhost:11434/api/chat`

**Models Required:**
- `llama3.1:8b-instruct-q4_K_M` (6.3 GB)
- `llama3:8b-instruct-q4_K_M` (optional, for cross-validation)
- `qwen2:7b-instruct-q4_K_M` (optional, for cross-validation)
- `bge-m3` (200 MB, for E4 embeddings)

**Installation:**
```bash
# Download from ollama.com
curl -fsSL https://ollama.com/install.sh | sh  # Linux
# Or use installer on Windows

# Pull models
ollama pull llama3.1:8b-instruct-q4_K_M
ollama pull bge-m3
```

**API Contract:**
- Request: `POST /api/chat` with JSON body `{"model": str, "messages": List[dict], "stream": bool, "options": dict}`
- Response: NDJSON stream with `{"message": {"content": str}, "done": bool, "prompt_eval_count": int, "eval_count": int}`

**Network:** Binds to localhost by default (no external access)

---

### Original Paper Repository
**Location:** `external/pia-defense-by-attack/`

**Purpose:** Ground truth for prompt generation

**Integration:** Direct Python import (not pip package)

**Files Used:**
- `instruction_attack_defense_tools.py` (prompt generation)
- `data/crafted_instruction_data_davinci.json` (direct dataset)
- `data/crafted_instruction_data_qa.json` (indirect/utility dataset)

**Version Control:** Assumed Git submodule or manual clone

**Update Policy:** Read-only (never modify)

---

## Dependency Installation Order

### Minimal Install (Core Experiments Only)
```bash
# 1. Python 3.11+
python --version

# 2. Ollama
# Download from ollama.com, install

# 3. Models
ollama pull llama3.1:8b-instruct-q4_K_M

# 4. Python packages (minimal)
pip install numpy python-docx matplotlib

# 5. External repo
# (Assumed already cloned to external/pia-defense-by-attack)

# 6. Run tests
cd code && python -m unittest discover -s tests
```

---

### Full Install (Core + E4)
```bash
# Steps 1-5 from above, plus:

# 6. E4 models
ollama pull bge-m3

# 7. E4 packages
pip install lightrag==1.5.8 gradio pypdf

# 8. Run E4 tests
python -m unittest code.tests.test_rag_engine
python -m unittest code.tests.test_rag_common
python -m unittest code.tests.test_rag_app
```

---

## Dependency Pinning Strategy

### Pinned Dependencies
- **LightRAG:** `==1.5.8` (API stability critical for E4)

### Unpinned Dependencies
- **Gradio:** Latest stable (UI changes low risk)
- **pypdf:** Latest stable (PDF extraction stable API)
- **numpy:** Any (only via external repo)
- **python-docx:** Latest stable (output format stable)
- **matplotlib:** Latest stable (simple usage)

**Rationale:**
- LightRAG 1.5.8 tested and validated
- Other packages have stable APIs, breaking changes rare
- Unpinning reduces maintenance burden (no security patch lag)

**Risk Mitigation:**
- 91 tests catch breaking changes early
- BAN_GIAO.md documents working versions

---

## Dependency Vulnerabilities

### Security Considerations

#### Ollama (Local Service)
- **Exposure:** Binds to localhost:11434 by default
- **Risk:** None (no internet exposure)
- **Mitigation:** Firewall blocks external access

#### LightRAG (Vector DB)
- **Exposure:** Working directory (`runtime/rag_e4/`)
- **Risk:** Document fragments in cache
- **Mitigation:** Add `runtime/` to `.gitignore`

#### Gradio (Web Demo)
- **Exposure:** Binds to 127.0.0.1:7860 by default
- **Risk:** None (local only)
- **Mitigation:** Avoid `--share` flag in production

#### External Repo (Untrusted Code)
- **Exposure:** Direct import of `instruction_attack_defense_tools.py`
- **Risk:** Malicious code (if repo compromised)
- **Mitigation:** 
  - Pin to specific commit (Git submodule)
  - Code review before import
  - 15 unit tests validate behavior

---

## Dependency Update Policy

### When to Update

#### LightRAG
- **Trigger:** Security vulnerability, critical bug fix
- **Process:** 
  1. Update version in code
  2. Run 53 E4 tests
  3. Run smoke test (`--per-doc 1`)
  4. Update this document

#### Gradio
- **Trigger:** Breaking UI change detected by tests
- **Process:**
  1. Update code (fix API changes)
  2. Run 8 UI tests
  3. Manual demo verification

#### Ollama
- **Trigger:** New model release, API deprecation
- **Process:**
  1. Pull new model tag
  2. Run full core test suite (38 tests)
  3. Run smoke test (n=10)
  4. Update BAN_GIAO.md with version

---

### Breaking Changes History

| Date | Dependency | Change | Impact | Resolution |
|---|---|---|---|---|
| 2026-12-06 | Ollama | 0.35.1 → 0.40.21 | Field name changes in API response | Updated rag_engine.py error handling |
| — | LightRAG | 1.4.x → 1.5.8 | Query param API changed | Pin to 1.5.8, update LoopRunner |

---

## Dependency Alternatives Considered

### For RAG (chose LightRAG)
| Alternative | Pros | Cons | Decision |
|---|---|---|---|
| **LangChain** | Rich ecosystem, many integrations | Heavy (100+ dependencies), slow | ❌ Too complex |
| **LlamaIndex** | Good docs, active community | Requires OpenAI-style API | ❌ Not Ollama-native |
| **ChromaDB** | Simple vector store | No built-in chunking/retrieval | ❌ Too low-level |
| **Weaviate** | Production-ready, scalable | Requires separate server | ❌ Overkill for demo |
| **LightRAG** | Lightweight, Ollama-native, vector-only mode | Younger project, less docs | ✅ **Chosen** |

---

### For Demo UI (chose Gradio)
| Alternative | Pros | Cons | Decision |
|---|---|---|---|
| **Gradio** | Fast prototyping, good defaults | Less control over layout | ✅ **Chosen** |
| **Streamlit** | Better state management | Slower, more boilerplate | ❌ Overkill |
| **Flask** | Full control | Requires HTML/CSS/JS | ❌ Too much effort |

---

### For PDF Extraction (chose pypdf)
| Alternative | Pros | Cons | Decision |
|---|---|---|---|
| **pypdf** | Lightweight, simple | No OCR | ✅ **Chosen** |
| **PyPDF2** | Older, more stable | Less maintained | ❌ Deprecated |
| **pdfplumber** | OCR support | Heavier | ❌ Not needed |

---

## Dependency Graph Complexity

### Dependency Depth

**harness.py:**
```
harness.py
├── external repo (depth 1)
│   └── numpy (depth 2)
└── urllib (stdlib)
```

**rag_engine.py:**
```
rag_engine.py
├── lightrag (depth 1)
│   ├── nano-vectordb (depth 2)
│   ├── networkx (depth 2)
│   └── ollama (depth 2)
└── harness.py (depth 1)
    └── external repo (depth 2)
```

**rag_app.py:**
```
rag_app.py
├── gradio (depth 1)
├── pypdf (depth 1)
├── rag_engine.py (depth 1)
│   └── lightrag (depth 2)
└── rag_common.py (depth 1)
```

**Maximum Depth:** 3 (rag_app → rag_engine → lightrag → nano-vectordb)

---

### Circular Dependencies
**None detected.** All dependencies are acyclic.

**Validation:**
- `rag_common.py` has zero dependencies (pure functions)
- `harness.py` does not import any application module
- E4 modules (`rag_*`) import `harness.py` but not vice versa

---

## Dependency Isolation

### Test Isolation
**Strategy:** Lazy imports and mock backends allow tests to run without heavy dependencies.

**Example (rag_engine.py):**
```python
def _make_backend(self):
    from lightrag import LightRAG  # Lazy import
    # ... configure LightRAG
    
# In tests:
backend = None  # Dry-run mode, no LightRAG needed
engine = RagEngine(..., backend=backend)
```

**Example (run_rag_eval.py):**
```python
if args.dry_run:
    engine_factory = lambda corpus: DryRunEngine(corpus, ...)  # Mock
    client = DryRunClient()  # No Ollama
else:
    engine_factory = lambda corpus: RagEngine(...)  # Real LightRAG
    client = OllamaClient(...)  # Real Ollama
```

**Result:** 53 E4 tests run without installing LightRAG or running Ollama.

---

### Core/E4 Isolation
**E1/E2 extensions** register via `EXTRA_*` dicts, never modify core lists.

**Test validation:**
```python
# test_extensions.py
def test_e1_attacks_isolated():
    assert "Adaptive-Dismiss" not in harness.ATTACKS
    assert "Adaptive-Dismiss" in extensions.EXTRA_ATTACKS
```

**Result:** E1/E2 can be removed without breaking core replication.

---

## Dependency Audit

### License Compatibility
| Package | License | Compatible with Academic Use |
|---|---|---|
| numpy | BSD-3-Clause | ✅ Yes |
| python-docx | MIT | ✅ Yes |
| matplotlib | PSF (Python-like) | ✅ Yes |
| lightrag | Apache-2.0 | ✅ Yes |
| gradio | Apache-2.0 | ✅ Yes |
| pypdf | BSD-3-Clause | ✅ Yes |
| external repo | MIT (assumed) | ✅ Yes |

**Conclusion:** All dependencies compatible with academic research publication.

---

### Dependency Size
| Package | Size (Installed) | Notes |
|---|---|---|
| numpy | ~50 MB | Via external repo only |
| python-docx | ~2 MB | Small |
| matplotlib | ~80 MB | Includes fonts |
| lightrag | ~5 MB | + 15 MB per corpus (vector DB) |
| gradio | ~100 MB | Includes UI assets |
| pypdf | ~1 MB | Small |
| **Total** | ~240 MB | Excluding Ollama models |

**Ollama Models:**
- llama3.1 Q4_K_M: 6.3 GB
- bge-m3: 200 MB
- **Total:** 6.5 GB

**Grand Total (Python + Models):** ~6.74 GB

---

## Dependency Timeline

### Project Lifecycle Dependency Changes

**2026-12-01 (Initial Replication):**
- harness.py imports external repo
- Ollama 0.35.1 installed
- numpy, python-docx, matplotlib installed

**2026-12-02 (E1/E2 Extensions):**
- extensions.py added (no new dependencies)
- make_vi_dataset.py added (stdlib only)

**2026-12-06 (E4 RAG):**
- LightRAG 1.5.8 installed
- Gradio installed
- pypdf installed
- Ollama updated to 0.40.21 (on new machine)
- bge-m3 model pulled

**Future (E3 Planned):**
- Snort or custom rule engine (TBD)

---

## Dependency Troubleshooting

### Common Issues

#### Issue: LightRAG import fails
**Symptom:** `ModuleNotFoundError: No module named 'lightrag'`

**Solution:**
```bash
pip install lightrag==1.5.8
```

**Prevention:** Run E4 tests in dry-run mode first (no LightRAG needed)

---

#### Issue: Ollama connection refused
**Symptom:** `urllib.error.URLError: <urlopen error [Errno 111] Connection refused>`

**Solution:**
1. Check Ollama is running: `ollama list`
2. Start Ollama service: `ollama serve` (Linux) or restart Ollama app (Windows)
3. Verify endpoint: `curl http://localhost:11434/api/tags`

---

#### Issue: UTF-8 encoding errors on Windows
**Symptom:** `UnicodeEncodeError: 'charmap' codec can't encode character`

**Solution:**
```bash
set PYTHONUTF8=1  # Windows CMD
$env:PYTHONUTF8=1  # PowerShell
```

**Prevention:** All `.py` files have:
```python
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
```

---

#### Issue: Gradio port already in use
**Symptom:** `OSError: [Errno 48] Address already in use`

**Solution:**
```bash
# Use different port
python code/rag_app.py --port 7861

# Or kill existing process
lsof -ti:7860 | xargs kill  # Linux/Mac
netstat -ano | findstr :7860  # Windows (then taskkill /PID <pid>)
```

---

## Dependency Documentation

### Where to Find Dependency Info

| Package | Documentation URL |
|---|---|
| **LightRAG** | https://github.com/HKUDS/LightRAG |
| **Gradio** | https://gradio.app/docs |
| **pypdf** | https://pypdf.readthedocs.io |
| **python-docx** | https://python-docx.readthedocs.io |
| **matplotlib** | https://matplotlib.org/stable/index.html |
| **Ollama** | https://ollama.com/docs |
| **numpy** | https://numpy.org/doc |

---

## Dependency Maintenance Checklist

### Monthly Review
- [ ] Check for security advisories (GitHub Dependabot, Snyk)
- [ ] Review LightRAG releases for critical fixes
- [ ] Check Ollama version for model updates
- [ ] Run full test suite (91 tests)

### Before Paper Submission
- [ ] Document exact versions in BAN_GIAO.md
- [ ] Export `pip freeze` to requirements.txt
- [ ] Archive Ollama models (or document pull commands)
- [ ] Verify external repo commit hash

### Handover Checklist
- [ ] All dependencies listed in this document
- [ ] Installation instructions tested on clean machine
- [ ] Troubleshooting guide covers common issues
- [ ] Dependency licenses verified for publication
