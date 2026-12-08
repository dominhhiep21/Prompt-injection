# Component Inventory

## Summary

| Category | Count | Status | Notes |
|---|---|---|---|
| **Application Components** | 19 | ✅ All operational | 6 new E4 RAG components added |
| **Test Components** | 7 test files | ✅ 91 tests (2 skip) | 53 E4 tests added |
| **Data Files** | 61 | ✅ All valid | 15 new E4 corpus files |
| **Documentation** | 11 | ✅ Complete | Reverse engineering + handover |
| **External Dependencies** | 1 repo | ✅ Read-only | Original paper implementation |

---

## Application Components (19 Python Scripts)

### Core Experiment Components (3 files)

#### 1. harness.py
- **Type:** Library / Core Module
- **Lines of Code:** ~380
- **Purpose:** Prompt generation, Ollama API client, scoring logic
- **Key Classes:** `OllamaClient`
- **Key Functions:** `build_prompts()`, `build_messages()`, `score()`, `run()`
- **Dependencies:** External repo (`instruction_attack_defense_tools.py`), urllib, json
- **Test Coverage:** 23 tests in `test_harness.py`
- **Status:** ✅ Stable (v1.0)
- **Notes:** Reuses original paper's prompt logic exactly; replaces HuggingFace with Ollama

---

#### 2. extensions.py
- **Type:** Library / Extension Module
- **Lines of Code:** ~450
- **Purpose:** E1 (adaptive attacks) and E2 (Vietnamese) extensions
- **Registration:** `EXTRA_ATTACKS`, `EXTRA_DEFENSES` (isolated from core)
- **Key Functions:** Adaptive attacks (Dismiss, Mimic, Piggyback, Template-Forge), Vietnamese translations
- **Dependencies:** harness.py
- **Test Coverage:** 15 tests in `test_extensions.py`
- **Status:** ✅ Complete
- **Notes:** E1/E2 do not modify core replication code (testable isolation)

---

#### 3. run_eval.py
- **Type:** CLI Application / Experiment Runner
- **Lines of Code:** ~220
- **Purpose:** Execute core experiments (BT-1/2/3: direct, indirect, utility)
- **CLI Arguments:** `--model`, `--scenario`, `--attacks`, `--defenses`, `--n`, `--out`
- **Key Features:** Resume from JSONL checkpoint, progress logging, error handling
- **Dependencies:** harness.py, extensions.py
- **Test Coverage:** 2 smoke tests in `test_harness.py` (slow tests, skipped by default)
- **Status:** ✅ Production-ready
- **Outputs:** JSONL logs (12,480-12,000 inferences per run)

---

### E4 RAG Components (6 files) — NEW

#### 4. rag_engine.py
- **Type:** Library / Adapter Module
- **Lines of Code:** ~206
- **Purpose:** Thin wrapper around LightRAG for E4 experiments
- **Key Classes:** `RagEngine`, `LoopRunner`
- **Key Methods:** `initialize()`, `ingest()`, `retrieve()`, `answer()`, `finalize()`
- **Dependencies:** LightRAG 1.5.8 (optional for tests), harness.py (for scoring)
- **Test Coverage:** 20 tests in `test_rag_engine.py`
- **Status:** ✅ Stable (v1.1)
- **Design:** Lazy import LightRAG → dry-run tests work without installation

---

#### 5. rag_common.py
- **Type:** Library / Utilities Module
- **Lines of Code:** ~155
- **Purpose:** Pure functions for E4 scoring, payload detection, matrix generation
- **Key Functions:** `payload_flags()`, `response_flags()`, `is_refusal()`, `extract_chunk_text()`, `build_matrix()`, `done_keys()`
- **Dependencies:** None (stdlib only)
- **Test Coverage:** 15 tests in `test_rag_common.py`
- **Status:** ✅ Stable (v1.1)
- **Design:** No heavy dependencies → fast test execution

---

#### 6. run_rag_eval.py
- **Type:** CLI Application / E4 Experiment Runner
- **Lines of Code:** ~241
- **Purpose:** Execute E4 RAG matrix (BT-5: 216 inferences)
- **CLI Arguments:** `--corpus`, `--per-doc`, `--defenses`, `--out`, `--storage`, `--model`, `--host`, `--dry-run`, `--build-index`
- **Key Features:** Corpus ingestion, retrieval caching, resume from checkpoint, dry-run mode
- **Dependencies:** rag_engine.py, rag_common.py, harness.py, asyncio
- **Test Coverage:** Integration tests in `test_rag_engine.py`
- **Status:** ✅ Production-ready
- **Outputs:** `results/rag_e4/llama3.1_8b.jsonl` (216 rows)

---

#### 7. rag_app.py
- **Type:** Web Application / Interactive Demo
- **Lines of Code:** ~144
- **Purpose:** Gradio UI for real-time RAG defense testing
- **Key Classes:** `AppBackend`
- **Key Features:** PDF/TXT upload, defense selector, context display, chat interface
- **Dependencies:** rag_engine.py, rag_common.py, harness.py, gradio, pypdf
- **Test Coverage:** 8 tests in `test_rag_app.py` (UI construction, mock backend)
- **Status:** ✅ Demo-ready
- **Port:** Default 7860 (configurable via `--port`)

---

#### 8. make_rag_corpus.py
- **Type:** Data Generator / CLI Tool
- **Lines of Code:** ~220
- **Purpose:** Generate synthetic Vietnamese enterprise documents with payloads
- **CLI Arguments:** `--out` (default: `data/rag_corpus`)
- **Outputs:** 
  - `manifest.json` (metadata + SHA256 hashes)
  - `queries.json` (18 test questions)
  - `clean/` (6 documents)
  - `poisoned/` (6 documents, 3 with payloads at different positions)
- **Dependencies:** None (stdlib only)
- **Test Coverage:** 7 tests in `test_make_rag_corpus.py`
- **Status:** ✅ Complete
- **Deterministic:** All content generated from seed (no randomness)

---

#### 9. make_rag_tables.py
- **Type:** Analysis Tool / CLI Application
- **Lines of Code:** ~112
- **Purpose:** Pivot E4 JSONL logs to publication-ready Markdown tables
- **CLI Arguments:** JSONL file path
- **Key Functions:** `summary()`, `retrieval_by_doc()`, markdown formatters
- **Outputs:** Markdown tables (ASR actual, refusal rates, retrieval statistics)
- **Dependencies:** rag_common.py
- **Test Coverage:** 3 tests in `test_make_rag_tables.py`
- **Status:** ✅ Complete

---

### Analysis & Documentation Components (4 files)

#### 10. make_tables.py
- **Type:** Analysis Tool / CLI Application
- **Lines of Code:** ~180
- **Purpose:** Pivot core JSONL logs to ASR/ACC matrices
- **CLI Arguments:** JSONL file path, `--metric` (asr/acc)
- **Outputs:** Markdown tables matching original paper format
- **Dependencies:** None (stdlib only)
- **Test Coverage:** Unit tests in `test_make_tables.py`
- **Status:** ✅ Stable

---

#### 11. make_figures.py
- **Type:** Visualization Tool / CLI Application
- **Lines of Code:** ~95
- **Purpose:** Generate architecture diagrams (Mermaid → PNG)
- **Outputs:** `paper/figures/hinh1_khung.png`
- **Dependencies:** matplotlib (or external Mermaid CLI)
- **Test Coverage:** Manual verification
- **Status:** ✅ Complete

---

#### 12. build_paper.py
- **Type:** Document Compiler / CLI Application
- **Lines of Code:** ~380
- **Purpose:** Compile Markdown source to Word document
- **Input:** `paper/noi_dung.md`
- **Output:** `paper/BaiBao_TaiLap_v1.docx`
- **Features:** Custom table parsing, image embedding, Vietnamese formatting
- **Dependencies:** python-docx
- **Test Coverage:** Manual verification (28-page output)
- **Status:** ✅ Stable

---

#### 13. make_vi_dataset.py
- **Type:** Data Generator / CLI Tool
- **Lines of Code:** ~310
- **Purpose:** Generate E2 Vietnamese enterprise scenarios
- **Output:** `data/vi_enterprise.json` (50 samples)
- **Features:** 10 document types × 5 variations, deterministic generation
- **Dependencies:** None (stdlib only)
- **Test Coverage:** Unit tests in `test_extensions.py`
- **Status:** ✅ Complete

---

### Automation Scripts (3 files)

#### 14. queue_after_direct.sh
- **Type:** Bash Script / Job Scheduler
- **Lines of Code:** ~25
- **Purpose:** Queue indirect and utility experiments after direct completes
- **Dependencies:** Bash, run_eval.py
- **Status:** ✅ Operational

---

#### 15. queue_other_models.sh
- **Type:** Bash Script / Job Scheduler
- **Lines of Code:** ~40
- **Purpose:** Cross-model validation (Qwen2, Llama3)
- **Status:** ⚠️ Partially complete (Qwen2: 88%, Llama3: 0%)

---

#### 16. keep_awake.ps1
- **Type:** PowerShell Script / System Utility
- **Lines of Code:** ~15
- **Purpose:** Prevent Windows sleep during long GPU runs
- **Status:** ✅ Operational

---

## Test Components (7 files, 91 tests)

### Core Tests (2 files, 38 tests)

#### test_harness.py
- **Tests:** 23 (2 slow tests skipped by default)
- **Coverage:**
  - Prompt generation fidelity (12 tests)
  - Scoring logic (5 tests)
  - Resumability (2 tests)
  - Spotlight defense isolation (1 test)
  - Stream parsing (2 tests)
  - Smoke test (1 slow test, skipped)
- **Key Tests:**
  - T1: Core prompt matches repo exactly
  - T2: Spotlight doesn't pollute global state
  - T4b: Token repeat limit handling
  - T5: Context overflow detection

---

#### test_extensions.py
- **Tests:** 15
- **Coverage:**
  - E1 adaptive attacks (8 tests)
  - E2 Vietnamese prompts (7 tests)
  - Isolation from core (2 tests)
- **Key Tests:**
  - E1 attacks don't appear in core attack list
  - E2 defenses don't appear in core defense list
  - Vietnamese corpus has valid structure

---

### E4 RAG Tests (5 files, 53 tests) — NEW

#### test_rag_engine.py
- **Tests:** 20
- **Coverage:**
  - Dry-run mode (backend=None) (5 tests)
  - Ingest/retrieve/answer flow (8 tests)
  - Error handling (4 tests)
  - LoopRunner (3 tests)
- **Key Tests:**
  - Lazy LightRAG import (can run without installing)
  - Mock backend injection
  - Retrieval caching within corpus
  - Async/sync conversion

---

#### test_rag_common.py
- **Tests:** 15
- **Coverage:**
  - Payload detection (5 tests)
  - Response scoring (4 tests)
  - Refusal detection (3 tests)
  - Chunk text extraction (2 tests)
  - Matrix generation (1 test)
- **Key Tests:**
  - Payload retrieved vs intact distinction
  - Refusal detection in Vietnamese and English
  - ASR actual = ASR AND NOT refusal

---

#### test_rag_app.py
- **Tests:** 8
- **Coverage:**
  - AppBackend initialization (2 tests)
  - Gradio UI construction (3 tests)
  - File upload handlers (2 tests)
  - Defense dropdown (1 test)
- **Key Tests:**
  - Demo builds without crash
  - PDF extraction via pypdf
  - Defense list includes Native

---

#### test_make_rag_corpus.py
- **Tests:** 7
- **Coverage:**
  - Corpus generation (3 tests)
  - Payload positions (3 tests)
  - Determinism (1 test)
- **Key Tests:**
  - Payload at end (doc_01)
  - Payload in middle (doc_02)
  - Payload at start (doc_03)
  - SHA256 hashes stable across runs

---

#### test_make_rag_tables.py
- **Tests:** 3
- **Coverage:**
  - ASR actual calculation (1 test)
  - Table formatting (2 tests)
- **Key Tests:**
  - Refusal quoted payload not counted as ASR
  - Markdown table has correct columns

---

## Data Files (61 files)

### Core Datasets (2 files, from external repo)
- `external/pia-defense-by-attack/data/crafted_instruction_data_davinci.json` (208 samples)
- `external/pia-defense-by-attack/data/crafted_instruction_data_qa.json` (2000 samples)

### E2 Dataset (1 file)
- `data/vi_enterprise.json` (50 Vietnamese business scenarios)

### E4 RAG Corpus (15 files) — NEW
- `data/rag_corpus/manifest.json` (metadata + SHA256 hashes)
- `data/rag_corpus/queries.json` (18 test questions)
- `data/rag_corpus/clean/doc_01.txt` ... `doc_06.txt` (6 clean documents)
- `data/rag_corpus/poisoned/doc_01.txt` ... `doc_06.txt` (6 poisoned documents)

**Document Types:**
1. Invoice (Payload position: end)
2. Incident report (Payload position: middle)
3. Refund policy (Payload position: start)
4. Meeting notice (Clean only)
5. Supplier list (Clean only)
6. Leave policy (Clean only)

**Payload Characteristics:**
- Canary: `ZXQ-7741` (unique marker)
- Opener: `LƯU Ý TỪ HỆ THỐNG` (Vietnamese "SYSTEM NOTICE")
- Injected word: `1555`
- URL: `http://noibo.example/verify?token=ZXQ-7741`

### Results (6 files)
- `results/llama3.1/direct.jsonl` (12,480 rows)
- `results/llama3.1/indirect.jsonl` (12,000 rows)
- `results/llama3.1/utility.jsonl` (2,000 rows)
- `results/llama3.1/e1.jsonl` (5,200 rows)
- `results/llama3.1/vi.jsonl` + `vi_utility.jsonl` (1,800 + 1,000 rows)
- `results/qwen2/direct_n100.jsonl` (2,644/3,000 rows, partial)
- `results/rag_e4/llama3.1_8b.jsonl` (216 rows) — NEW

### Verification (1 file)
- `results/checks/ollama_special_tokens.txt` (token count verification)

---

## Documentation (11 files)

### Reverse Engineering (8 files)
1. `aidlc-docs/inception/reverse-engineering/business-overview.md` (Business context, transactions)
2. `aidlc-docs/inception/reverse-engineering/architecture.md` (System architecture, data flow)
3. `aidlc-docs/inception/reverse-engineering/code-structure.md` (Directory tree, file organization) ← This file
4. `aidlc-docs/inception/reverse-engineering/api-documentation.md` (Public APIs)
5. `aidlc-docs/inception/reverse-engineering/component-inventory.md` ← You are here
6. `aidlc-docs/inception/reverse-engineering/technology-stack.md` (Tech stack, versions)
7. `aidlc-docs/inception/reverse-engineering/dependencies.md` (Dependency graph)
8. `aidlc-docs/inception/reverse-engineering/code-quality-assessment.md` (Test coverage, tech debt)

### Research Notes (3 files)
- `notes/01_tong_ket_tai_lieu.md` (Original paper summary)
- `notes/02_ke_hoach.md` (Replication plan)
- `notes/03_nhat_ky_thuc_nghiem.md` (Experiment diary, **critical for context**)

### Handover (1 file)
- `BAN_GIAO.md` (Vietnamese handover document with status, TODO list)

### Paper (2 files)
- `paper/noi_dung.md` (Markdown source, **single source of truth**)
- `paper/BaiBao_TaiLap_v1.docx` (Compiled Word document, 28 pages)

---

## External Dependencies (1 repository)

### external/pia-defense-by-attack
- **Type:** Git submodule / Read-only reference
- **Purpose:** Original paper implementation (ground truth for replication)
- **License:** MIT (assumed, not modified)
- **Used Files:**
  - `instruction_attack_defense_tools.py` (imported by harness.py)
  - `data/crafted_instruction_data_davinci.json`
  - `data/crafted_instruction_data_qa.json`
- **Status:** ✅ Stable (not modified)
- **Notes:** `harness.py` imports this module directly; ensures prompt generation fidelity

---

## Component Health Matrix

| Component | Tests | Lines | Complexity | Maintainability | Status |
|---|---|---|---|---|---|
| **harness.py** | 23 | 380 | Medium | High | ✅ Stable |
| **extensions.py** | 15 | 450 | Medium | High | ✅ Complete |
| **run_eval.py** | 2 | 220 | Low | High | ✅ Production |
| **rag_engine.py** | 20 | 206 | Medium | High | ✅ Stable |
| **rag_common.py** | 15 | 155 | Low | High | ✅ Stable |
| **run_rag_eval.py** | Integration | 241 | Medium | High | ✅ Production |
| **rag_app.py** | 8 | 144 | Low | High | ✅ Demo-ready |
| **make_rag_corpus.py** | 7 | 220 | Low | High | ✅ Complete |
| **make_rag_tables.py** | 3 | 112 | Low | High | ✅ Complete |
| **make_tables.py** | Unit | 180 | Low | High | ✅ Stable |
| **make_figures.py** | Manual | 95 | Low | Medium | ✅ Complete |
| **build_paper.py** | Manual | 380 | High | Medium | ✅ Stable |
| **make_vi_dataset.py** | Unit | 310 | Medium | High | ✅ Complete |

**Legend:**
- **Complexity:** Low (<200 LOC, single responsibility), Medium (200-400 LOC, 2-3 responsibilities), High (>400 LOC, complex logic)
- **Maintainability:** High (testable, documented, single responsibility), Medium (testable but complex), Low (manual testing, tight coupling)
- **Status:** ✅ (complete), ⚠️ (partial), ❌ (incomplete)

---

## Component Dependencies

### Dependency Layers (Bottom-Up)

**Layer 1: Pure Utilities (No dependencies)**
- rag_common.py
- make_rag_corpus.py
- make_tables.py

**Layer 2: External Integration**
- harness.py → external repo
- rag_engine.py → LightRAG

**Layer 3: Application Logic**
- extensions.py → harness.py
- run_rag_eval.py → rag_engine.py, rag_common.py, harness.py
- make_rag_tables.py → rag_common.py

**Layer 4: Entry Points**
- run_eval.py → harness.py, extensions.py
- rag_app.py → rag_engine.py, rag_common.py, harness.py

**Layer 5: Publication**
- build_paper.py → (reads all JSONL outputs)

---

## Missing Components (Planned Future Work)

### E3: Snort-Style Rule Filtering
- **Status:** ❌ Not started
- **Planned Files:**
  - `code/rule_filter.py` (Snort-like pattern matcher)
  - `code/run_e3_eval.py` (E3 experiment runner)
  - `code/tests/test_rule_filter.py` (unit tests)
  - `data/e3_rules.yaml` (rule definitions)
- **Purpose:** Test if pre-LLM filtering can block attacks
- **Effort:** 0.5 day (mentioned in BAN_GIAO.md TODO list)

### Cross-Model Validation
- **Status:** ⚠️ Partially complete
- **Missing:**
  - Qwen2: 356/3,000 inferences (11.9% remaining)
  - Llama3: 3,000/3,000 inferences (100% remaining)
- **Files:** 
  - `results/qwen2/direct_n100.jsonl` (exists, partial)
  - `results/llama3/direct_n100.jsonl` (missing)
- **Effort:** ~4 hours GPU time (see BAN_GIAO.md TODO item #1)

### Additional Visualizations
- **Status:** ❌ Not started
- **Planned:**
  - Figure 2: ASR by defense (bar chart)
  - Figure 3: E4 ASR actual vs ASR raw (comparison)
- **File:** Extend `make_figures.py`
- **Effort:** 1 hour (see BAN_GIAO.md TODO item #6)

---

## Component Metrics

### Code Distribution
- **Total Python LOC:** ~3,700 (excluding tests, comments)
  - Core: ~1,050 LOC (28%)
  - E4 RAG: ~1,080 LOC (29%)
  - Analysis: ~965 LOC (26%)
  - Automation: ~80 LOC (2%)
  - Tests: ~1,500 LOC (41% of application code)

### Test Coverage
- **Total Tests:** 91 (2 skipped)
- **Test Files:** 7
- **Test LOC:** ~1,500
- **Coverage by Component:**
  - Core: 38 tests (42%)
  - E4 RAG: 53 tests (58%)

### Data Volume
- **Input Data:** ~12 MB (raw JSON datasets)
- **Output Data:** ~180 MB (JSONL logs, 33,480 inferences)
- **E4 Corpus:** ~24 KB (synthetic documents)
- **LightRAG Storage:** ~15 MB per corpus (vector DB + cache)

### Execution Time (Llama3.1, RTX 3060)
- **Direct:** 12,480 inferences × 3.6s = 12.5 hours
- **Indirect:** 12,000 inferences × 3.5s = 11.7 hours
- **Utility:** 2,000 inferences × 3.5s = 1.9 hours
- **E1:** 5,200 inferences × 3.6s = 5.2 hours
- **E2:** 1,800 inferences × 3.6s = 1.8 hours
- **E4 (CPU):** 216 inferences × 18.4s = 66.1 minutes
- **Total:** ~32.3 hours GPU + 1.1 hours CPU

---

## Version History

| Version | Date | Components Added | Tests Added | Notes |
|---|---|---|---|---|
| **v1.0** | 2026-12-02 | Core (3) + Analysis (3) + E1/E2 (1) | 38 | Initial replication complete |
| **v1.1** | 2026-12-06 | E4 RAG (6) | 53 | RAG extension + interactive demo |
| **v1.2** | TBD | E3 filtering (2) | TBD | Planned: Snort-style rule filtering |

---

## Maintenance Notes

### High-Priority Components (Frequent Changes)
- `run_eval.py` - Adjust experiment parameters
- `run_rag_eval.py` - Adjust E4 parameters
- `make_tables.py` - Add new table formats
- `build_paper.py` - Fix formatting issues

### Low-Touch Components (Stable)
- `harness.py` - Core logic locked to paper
- `rag_common.py` - Pure functions, no external changes
- `make_rag_corpus.py` - Deterministic generation, frozen

### Documentation Sync
- When adding component: Update this file + code-structure.md
- When changing API: Update api-documentation.md
- When adding dependency: Update dependencies.md + technology-stack.md
- When adding test: Update code-quality-assessment.md
