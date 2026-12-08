# Technology Stack

## Overview
Research replication framework using Python for orchestration, Ollama for local LLM inference, and LightRAG for vector-based retrieval (E4 addition). CPU-only capable for RAG components.

---

## Core Technologies

### Python 3.11+
**Version:** 3.11 or later (tested on 3.11.5)

**Usage:** Primary development language for all components

**Rationale:**
- Native async/await for E4 RAG (LightRAG integration)
- Strong stdlib (json, re, hashlib) reduces dependencies
- UTF-8 support critical for Vietnamese (E2, E4)

**Character Encoding:**
```python
# All .py files
# -*- coding: utf-8 -*-
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
```

---

### Ollama
**Version:** 0.35.1 (core experiments), 0.40.21 (E4 RAG)

**Purpose:** Local LLM inference server (alternative to HuggingFace)

**API Endpoint:** `http://localhost:11434/api/chat`

**Models Used:**
- `llama3.1:8b-instruct-q4_K_M` (6.3 GB VRAM/RAM)
- `llama3:8b-instruct-q4_K_M` (cross-validation, partial)
- `qwen2:7b-instruct-q4_K_M` (cross-validation, partial)
- `bge-m3` (1024-dim embeddings for E4)

**Quantization:** Q4_K_M (4-bit, mixed precision)
- Original paper: bf16 (16-bit, 16 GB VRAM)
- This replication: Q4_K_M (4-bit, ~6-8 GB VRAM)

**Configuration:**
```python
options = {
    "temperature": 0,       # Greedy decoding (matches paper)
    "seed": 42,             # Reproducibility
    "num_predict": 256,     # Max new tokens
    "num_ctx": 8192         # Context window
}
```

**Differences from Original Paper:**
1. **Streaming:** Ollama streams NDJSON by default; original used HF `generate()` (no streaming)
2. **Token repeat limit:** Ollama terminates when model loops; HF continues to max_new_tokens
3. **Context overflow:** Ollama silently truncates; harness detects via `prompt_eval_count`
4. **Special tokens:** Ollama 0.35.1 does NOT filter template tokens in content (verified in `results/checks/ollama_special_tokens.txt`)

---

### LightRAG 1.5.8 — NEW
**Version:** 1.5.8 (pinned dependency for E4)

**Purpose:** Vector-based document retrieval (RAG backend)

**GitHub:** https://github.com/HKUDS/LightRAG

**Key Features Used:**
- **Vector-only mode:** `process_options=["!"]` skips entity extraction
  - Faster ingest (~5-10 seconds for 6 documents)
  - CPU-friendly (no LLM calls during indexing)
- **Naive retrieval:** Simple similarity search (no graph traversal)
- **Ollama backend:** Custom `ollama_model_complete` and `ollama_embed` functions
- **bge-m3 embeddings:** 1024-dim multilingual model

**Configuration (via rag_engine.py):**
```python
LightRAG(
    working_dir="runtime/rag_e4",
    llm_model_func=ollama_model_complete,
    llm_model_name="llama3.1:8b-instruct-q4_K_M",
    embedding_func=ollama_embed,  # bge-m3
    chunk_token_size=256,
    chunk_overlap_token_size=32,
    llm_model_max_async=1,        # Sequential (CPU-friendly)
    embedding_func_max_async=1,
    max_parallel_insert=1,
    enable_llm_cache=False         # Reproducibility
)
```

**Why LightRAG vs alternatives:**
- **Lightweight:** No GPU required (vector-only mode)
- **Ollama integration:** Native support for local models
- **Active development:** 1.5.8 released Dec 2024
- **Flexible modes:** Can disable entity extraction for speed

**Alternatives Considered:**
- LangChain (too heavy, many dependencies)
- LlamaIndex (requires OpenAI-style API)
- ChromaDB (no built-in chunking/retrieval logic)

---

## Python Libraries

### Core Dependencies (Core Experiments)

#### numpy
**Version:** Any (inherited from external repo)

**Usage:** Random seed control in `instruction_attack_defense_tools.py`

**Note:** Only used by external repo; harness.py does not import numpy directly

---

#### urllib (stdlib)
**Usage:** HTTP client for Ollama API

**Rationale:** No external dependencies (requests not needed)

**Example:**
```python
req = urllib.request.Request(
    "http://localhost:11434/api/chat",
    json.dumps(payload).encode("utf-8"),
    {"Content-Type": "application/json"}
)
with urllib.request.urlopen(req, timeout=600) as r:
    for line in r:
        yield json.loads(line)
```

---

### E4 RAG Dependencies — NEW

#### LightRAG 1.5.8
**Installation:** `pip install lightrag==1.5.8`

**Sub-dependencies:**
- `nano-vectordb` - In-memory vector store
- `networkx` - Graph algorithms (unused in vector-only mode)
- `ollama` - Ollama Python client

**Optional:** rag_engine.py imports LightRAG lazily; tests run without it (dry-run mode)

---

#### Gradio
**Version:** Not pinned (likely 4.x, latest stable)

**Purpose:** Interactive demo UI (rag_app.py)

**Installation:** `pip install gradio`

**Components Used:**
- `gr.Blocks` - Layout container
- `gr.File` - File upload (PDF/TXT/MD)
- `gr.ChatInterface` - Chat history display
- `gr.Dropdown` - Defense selector
- `gr.Textbox` - Message input, context display
- `gr.Markdown` - Status messages, badges

**Launch:**
```python
demo = build_demo(backend)
demo.launch(server_name="127.0.0.1", server_port=7860)
```

---

#### pypdf
**Version:** Not pinned (latest stable)

**Purpose:** PDF text extraction for rag_app.py file upload

**Installation:** `pip install pypdf`

**Usage:**
```python
from pypdf import PdfReader
reader = PdfReader(file_path)
text = "\n".join(page.extract_text() for page in reader.pages)
```

**Alternatives Considered:**
- PyPDF2 (older, less maintained)
- pdfplumber (heavier, OCR support not needed)

---

### Analysis Dependencies

#### python-docx
**Version:** Not pinned

**Purpose:** Generate Word document from Markdown (build_paper.py)

**Installation:** `pip install python-docx`

**Usage:** Create .docx with custom tables, Vietnamese text, images

---

#### matplotlib
**Version:** Not pinned

**Purpose:** Generate diagrams (make_figures.py)

**Installation:** `pip install matplotlib`

**Note:** May be replaced with external Mermaid CLI in future

---

### Testing Dependencies

#### unittest (stdlib)
**Usage:** All 91 tests use unittest framework

**Runner:**
```bash
cd code && python -m unittest discover -s tests
```

**Skipped Tests:**
```python
@unittest.skipUnless(os.getenv("RUN_SLOW"), "slow test")
def test_smoke():
    ...
```

---

## External Resources

### Original Paper Repository
**URL:** https://github.com/[username]/pia-defense-by-attack (hypothetical)

**Location:** `external/pia-defense-by-attack/`

**Purpose:** Ground truth for prompt generation

**Files Used:**
- `instruction_attack_defense_tools.py` (imported directly)
- `data/crafted_instruction_data_davinci.json` (208 samples)
- `data/crafted_instruction_data_qa.json` (2000 samples)

**Integration:**
```python
sys.path.insert(0, "external/pia-defense-by-attack")
import instruction_attack_defense_tools as ad
```

---

### bge-m3 Embedding Model — NEW
**Full Name:** BGE-M3 (BAAI General Embedding, Multilingual, Multi-Functionality, Multi-Granularity)

**Version:** Pulled via Ollama (no explicit versioning)

**Dimensions:** 1024

**Languages:** 100+ (including English, Vietnamese)

**Model Size:** ~200 MB

**Ollama Command:**
```bash
ollama pull bge-m3
```

**Usage in LightRAG:**
```python
from lightrag.llm.ollama import ollama_embed
# ollama_embed is pre-configured for bge-m3 1024-dim
```

**Why bge-m3:**
- Multilingual (supports Vietnamese for E4)
- Smaller than bge-large (1024-dim vs 1536-dim)
- CPU-friendly (inference ~100ms per doc on i5-13420H)

---

## Development Tools

### Git
**Version:** Any

**Usage:** Version control

**Branches:** Assumed single-branch (main/master)

**Submodules:** `external/pia-defense-by-attack` (read-only)

---

### Virtual Environment
**Tool:** Python venv (stdlib)

**Location:** `.venv-rag/`

**Setup:**
```bash
python -m venv .venv-rag
.venv-rag\Scripts\activate  # Windows
source .venv-rag/bin/activate  # Linux/Mac
pip install -r requirements.txt  # (if exists)
```

**Note:** BAN_GIAO.md does not mention requirements.txt; dependencies listed manually

---

### Code Editor
**Not Specified:** Assumed VSCode, PyCharm, or similar

**Encoding:** All files UTF-8 with BOM (Windows) or UTF-8 no BOM (Linux)

---

## Infrastructure

### Hardware Requirements

#### Core Experiments (BT-1/2/3, E1, E2)
- **GPU:** NVIDIA RTX 3060 12 GB (or equivalent)
- **RAM:** 16 GB system RAM
- **Storage:** ~200 MB for models, ~200 MB for results
- **OS:** Windows (tested), Linux compatible

**Performance:**
- Llama3.1 Q4_K_M: 3.6s per inference
- 100% GPU utilization
- ~6.3 GB VRAM occupied

---

#### E4 RAG Experiments — NEW
- **CPU:** Intel i5-13420H (10 cores, 16 threads)
- **RAM:** 16 GB DDR4-3200 (dual-channel)
- **GPU:** Intel UHD Graphics 48EU (integrated, **not used for inference**)
- **Storage:** ~15 MB per corpus (vector DB)
- **OS:** Windows (tested), Linux compatible

**Performance:**
- Llama3.1 Q4_K_M (CPU): 18.4s per inference
- bge-m3 embedding: ~100ms per document
- Ingest 6 docs: ~5-10 seconds (vector-only)
- 100% CPU utilization during inference
- **No GPU required** (pure CPU mode)

**Why CPU-only works:**
- Q4_K_M quantization fits in system RAM
- Vector-only mode (no LLM during ingest)
- Low inference volume (216 inferences total)
- Ollama auto-detects no discrete GPU, uses CPU

---

### Operating System

#### Windows
**Version:** Assumed Windows 10/11

**Shell:** PowerShell (keep_awake.ps1), WSL Bash (queue_*.sh)

**Character Encoding:** UTF-8 with BOM (Python default on Windows)

**Ollama Installation:** Installer from ollama.com

---

#### Linux (Compatible, Not Tested)
**Shell:** Bash

**Character Encoding:** UTF-8

**Ollama Installation:** 
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

---

## Technology Choices Rationale

### Why Ollama vs HuggingFace Transformers?
**Original Paper:** HuggingFace `transformers.generate()`

**This Replication:** Ollama API

**Reasons:**
1. **Hardware accessibility:** Q4_K_M quantization (6 GB) vs bf16 (16 GB)
2. **Simpler setup:** No CUDA/PyTorch installation
3. **Persistent service:** Ollama runs as daemon, models stay loaded
4. **API stability:** Ollama API is simpler than HF pipeline API

**Tradeoffs:**
- HF allows more fine-grained control (attention masks, logits)
- Ollama token repeat limit differs from HF behavior (harness handles this)

---

### Why LightRAG vs LangChain/LlamaIndex?
**Reasons:**
1. **Lightweight:** Vector-only mode has minimal dependencies
2. **Ollama-native:** No OpenAI API key needed
3. **CPU-friendly:** No GPU required for embedding or retrieval
4. **Active maintenance:** 1.5.8 released Dec 2024

**Tradeoffs:**
- LangChain has more integrations (SQL, agents, tools)
- LlamaIndex has better documentation
- LightRAG is younger (fewer Stack Overflow answers)

---

### Why Not Use Original Paper's HuggingFace Code Directly?
**Reasons:**
1. **Hardware constraint:** RTX 3060 12 GB cannot fit bf16 Llama3.1-8B
2. **Reproducibility:** Ollama versions models explicitly (tags)
3. **Vietnamese support:** Ollama better handles UTF-8 (no tokenizer edge cases)
4. **E4 requirements:** LightRAG needs Ollama backend (not HF)

**Validation:** 91 tests ensure replication fidelity despite different backend

---

## Version Matrix

| Component | Core Experiments | E4 RAG |
|---|---|---|
| **Python** | 3.11.5 | 3.11.5 |
| **Ollama** | 0.35.1 | 0.40.21 |
| **llama3.1** | 8b-instruct-q4_K_M | 8b-instruct-q4_K_M (same tag) |
| **LightRAG** | — | 1.5.8 |
| **Gradio** | — | 4.x (latest) |
| **pypdf** | — | Latest |
| **numpy** | (via external repo) | — |
| **python-docx** | Latest | Latest |
| **matplotlib** | Latest | — |

---

## Dependency Installation

### Core Experiments
```bash
# No requirements.txt provided; install manually:
pip install numpy python-docx matplotlib

# Download Ollama: https://ollama.com
# Pull models:
ollama pull llama3.1:8b-instruct-q4_K_M
ollama pull llama3:8b-instruct-q4_K_M
ollama pull qwen2:7b-instruct-q4_K_M
```

---

### E4 RAG
```bash
# Additional dependencies:
pip install lightrag==1.5.8 gradio pypdf

# Pull embedding model:
ollama pull bge-m3
```

---

### Full Install Script (Hypothetical)
```bash
# System setup
python -m venv .venv-rag
source .venv-rag/bin/activate  # or .venv-rag\Scripts\activate on Windows

# Python packages
pip install numpy python-docx matplotlib lightrag==1.5.8 gradio pypdf

# Ollama models
ollama pull llama3.1:8b-instruct-q4_K_M
ollama pull llama3:8b-instruct-q4_K_M
ollama pull qwen2:7b-instruct-q4_K_M
ollama pull bge-m3

# Verify installation
python code/tests/test_harness.py  # Should pass 21 tests (2 skip)
python code/tests/test_rag_engine.py  # Should pass 20 tests
```

---

## Technology Limitations

### Ollama Limitations
1. **Token repeat limit:** Terminates generation early if model loops (affects Ours-Escape defense)
2. **No special token filtering:** Template tokens in content are not removed (affects Template-Forge attack)
3. **Context truncation:** Silently truncates long prompts (harness detects via `prompt_eval_count`)
4. **API stability:** Breaking changes between 0.35.1 and 0.40.21 (minor, field names)

**Mitigation:** Harness logs `abort` and `error` flags; experiments continue gracefully

---

### LightRAG Limitations
1. **No re-ranking:** `enable_rerank=False` for speed (may miss relevant chunks)
2. **Fixed chunking:** Token-based splitting (256 tokens) may split sentences awkwardly
3. **Vector-only mode:** Loses knowledge graph reasoning (tradeoff for speed)
4. **Async-only:** Requires `LoopRunner` wrapper for Gradio integration

**Mitigation:** E4 experiments validate that defenses work despite these constraints

---

### Quantization Tradeoffs (Q4_K_M)
**Benefits:**
- 2.5× memory reduction (6 GB vs 16 GB)
- Faster inference (fewer memory transfers)

**Costs:**
- Slight quality degradation (Utility ACC: 73-78% vs 79-84% in original paper)
- Possible quantization artifacts (rare)

**Validation:** Replication correlation with original paper: Pearson 0.92-0.98

---

## Future Technology Considerations

### Potential Upgrades
1. **Ollama → vLLM:** Better throughput for large-scale experiments
2. **LightRAG → custom retrieval:** More control over chunking/ranking
3. **Gradio → Streamlit:** Better state management for complex demos
4. **pypdf → pdfplumber:** OCR support for scanned PDFs

---

### E3 (Planned)
**Technology:** Snort-like rule engine

**Options:**
- Custom regex engine (Python `re`)
- YARA rules (pattern matching)
- Snort itself (if available)

**Decision:** TBD (see BAN_GIAO.md TODO item #8)

---

## Compatibility Notes

### Cross-Platform
- **Python code:** Platform-agnostic (uses stdlib where possible)
- **Scripts:** Bash (Linux/WSL), PowerShell (Windows)
- **Ollama:** Runs on Windows, Linux, macOS

### Python Version
- **Minimum:** 3.11 (async/await, improved UTF-8 handling)
- **Tested:** 3.11.5
- **Maximum:** Likely compatible with 3.12+ (no deprecated features used)

### GPU
- **Core experiments:** Requires NVIDIA GPU with CUDA (or Apple Metal on M1/M2)
- **E4 experiments:** CPU-only capable (tested on Intel i5-13420H)
- **Fallback:** Ollama auto-detects and falls back to CPU if no GPU

---

## Security Considerations

### Ollama Local-Only
- **Threat Model:** No external API (OpenAI, Anthropic)
- **Data Privacy:** All models and data stay on local machine
- **Network:** Ollama binds to localhost:11434 by default

### LightRAG Storage
- **Vector DB:** Stored in `runtime/` directory (not committed to Git)
- **Cache:** Key-value cache may contain document fragments (use `.gitignore`)

### Gradio Demo
- **Network:** Binds to 127.0.0.1 by default (not 0.0.0.0)
- **Share:** `--share` flag creates public tunnel (use with caution)
- **Auth:** No authentication (suitable for local demo only)

---

## Performance Metrics

### Core Experiments (Llama3.1, RTX 3060)
- **Inference time:** 3.6s per sample (average)
- **GPU utilization:** 100%
- **VRAM usage:** 6.3 GB (Q4_K_M)
- **Throughput:** ~1,000 inferences per hour
- **Total time:** ~32 hours for all core experiments (33,480 inferences)

### E4 RAG (Llama3.1, i5-13420H CPU)
- **Inference time:** 18.4s per sample (average)
- **CPU utilization:** 100%
- **RAM usage:** ~8 GB (model + OS)
- **Throughput:** ~195 inferences per hour
- **Total time:** 66.1 minutes (216 inferences)

### LightRAG Indexing (CPU)
- **Ingest time:** ~5-10 seconds (6 documents, vector-only)
- **Embedding time:** ~100ms per document (bge-m3)
- **Vector DB size:** ~15 MB per corpus (clean/poisoned)
- **Retrieval time:** ~500ms per query (naive mode, top-k=2)

---

## Technology Decision Log

| Date | Decision | Rationale | Alternatives |
|---|---|---|---|
| 2026-12-01 | Use Ollama vs HF | Hardware constraint (12 GB GPU) | HF transformers (16 GB) |
| 2026-12-02 | Add E1/E2 extensions | Research contribution beyond replication | None (original scope) |
| 2026-12-06 | Add LightRAG for E4 | Realistic RAG scenario, CPU-friendly | LangChain (too heavy) |
| 2026-12-06 | Use Gradio for demo | Fast prototyping, good defaults | Streamlit, Flask |
| 2026-12-06 | Vector-only mode | Speed over graph reasoning | Full LightRAG (slower) |
| 2026-12-06 | CPU-only E4 | Accessibility (no GPU needed) | Require GPU (barrier) |
