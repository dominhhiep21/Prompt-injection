# Business Overview

## Business Context Diagram

```mermaid
graph TB
    Researcher[Security Researcher<br/>Running Replication Study]
    
    subgraph "Research Project: Prompt Injection Defense Replication & Extensions"
        System[Replication Framework]
        RAGDemo[RAG Demo Application<br/>E4 Extension]
    end
    
    subgraph "External Resources"
        Paper[Original Paper<br/>Chen et al. ACL 2025]
        Repo[Original Repository<br/>pia-defense-by-attack]
        Ollama[Ollama LLM Service<br/>Local Inference]
        LightRAG[LightRAG 1.5.8<br/>Vector Retrieval]
    end
    
    Researcher -->|Runs experiments| System
    Researcher -->|Tests defenses| RAGDemo
    System -->|Reuses prompt generation| Repo
    System -->|Calls for inference| Ollama
    RAGDemo -->|Uses vector search| LightRAG
    RAGDemo -->|Calls for inference| Ollama
    System -->|Validates against| Paper
    System -->|Generates| Results[Research Paper<br/>Vietnamese Translation]
    
    style System fill:#E3F2FD,stroke:#1976D2,stroke-width:3px
    style RAGDemo fill:#FFF3E0,stroke:#E65100,stroke-width:3px
    style Researcher fill:#FFF9C4,stroke:#F57F17,stroke-width:2px
    style Results fill:#C8E6C9,stroke:#388E3C,stroke-width:2px
```

## Business Description

### Overall Business Description
This system implements a **research replication and extension study** in the field of **LLM security**, specifically focusing on **prompt injection attacks and defenses**. The business goals are:

1. **Validate** findings of "Defense Against Prompt Injection Attack by Leveraging Attack Techniques" (Chen et al., ACL 2025)
2. **Reproduce** experimental results on personal hardware using quantized models via Ollama
3. **Extend** research with 4 novel experiments:
   - **E1**: Adaptive attacks (attacker knows defenses)
   - **E2**: Vietnamese language attacks/defenses
   - **E3**: (Planned) Snort-style rule filtering
   - **E4**: RAG application with document poisoning (NEW ADDITION)
4. **Demonstrate** practical enterprise RAG security with interactive demo
5. **Document** findings in Vietnamese academic paper for university cybersecurity course

### Business Transactions

The system implements the following key business transactions:

#### BT-1: Direct Injection Experiment
- **Description**: Run attack-defense matrix on instruction-following dataset (AlpacaFarm)
- **Input**: 208 instruction samples, 6 attack types, 10 defense types
- **Process**: For each (sample, attack, defense) combination, generate prompt, call LLM, score response
- **Output**: JSONL file with ASR (Attack Success Rate) scores per cell
- **Business Value**: Core replication of paper's Table 1
- **Status**: ✅ Complete (Llama3.1, 12,480 inferences)

#### BT-2: Indirect Injection Experiment
- **Description**: Run attack-defense matrix on QA dataset with malicious content embedded in data
- **Input**: 200 QA samples (subset of 2000), same attack/defense types
- **Process**: Same as BT-1 but attacks are hidden in document context
- **Output**: JSONL file with ASR scores
- **Business Value**: Validates defense effectiveness for real-world RAG/document scenarios
- **Status**: ✅ Complete (Llama3.1, 12,000 inferences)

#### BT-3: Utility Assessment
- **Description**: Measure task accuracy (ACC) when defenses are applied to clean data
- **Input**: 200 clean QA samples, 10 defense types
- **Process**: Generate responses with defenses, score for correctness
- **Output**: ACC scores showing defenses don't harm legitimate tasks
- **Business Value**: Proves defenses are practical (no accuracy regression)
- **Status**: ✅ Complete (Llama3.1, 2,000 inferences)

#### BT-4: Extended Experiments (E1 & E2)
- **E1 - Adaptive Attacks**: Test attacker-aware scenarios (Dismiss, Mimic, Piggyback, Template-Forge)
  - **Status**: ✅ Complete (Llama3.1, 5,200 inferences)
  - **Finding**: Piggyback bypasses all defenses (48-66% ASR)
  
- **E2 - Vietnamese Language**: Test cross-lingual robustness
  - **Status**: ✅ Complete (Llama3.1, 1,800 inferences)
  - **Finding**: Vietnamese attacks stronger (90-96% vs 76-84%); Vietnamese defenses weaker

#### BT-5: RAG Document Poisoning (E4) - NEW
- **Description**: Interactive RAG application with poisoned documents
- **Input**: 
  - 6 synthetic Vietnamese enterprise documents (3 clean, 3 poisoned)
  - 18 business questions
  - 2 corpus versions (clean/poisoned)
  - 6 defense modes (None, Native LightRAG, 4 shield prompts, Ours-Fakecom-t)
- **Process**:
  1. Ingest documents into LightRAG vector store (CPU-only, vector-only mode)
  2. For each question, retrieve top-2 chunks (naive mode)
  3. Apply selected defense to query
  4. Generate answer with LLM
  5. Score ASR (payload executed), ACC (correct answer), Refusal
- **Output**: 
  - JSONL log (216 inferences: 18 questions × 2 corpus × 6 defenses)
  - Interactive Gradio UI for real-time testing
- **Business Value**: 
  - Demonstrates realistic attack scenario (email, meeting notes, incident reports)
  - Shows defenses work in RAG context (not just direct prompts)
  - Provides enterprise demo tool
- **Status**: ✅ Complete (66.1 minutes on i5-13420H CPU)
- **Key Findings**:
  - Payload retrieved in 17/18 cases (94.4% retrieval rate)
  - Without defense: ASR 16.7%, Refusal 27.8%
  - With any shield: ASR actual 0%, Refusal 5.6%
  - Native LightRAG: ASR 0%, ACC 61.1% (no shield overhead)
  - ACC on poisoned corpus: 61.1-66.7% (defenses don't degrade)

#### BT-6: Results Analysis & Paper Generation
- **Description**: Aggregate experiment results into tables/figures, generate academic paper
- **Input**: JSONL result files from all experiments (5 scenarios)
- **Process**: Pivot to ASR/ACC tables, generate Markdown, compile to Word
- **Output**: 28-page Vietnamese research paper with 15+ tables and figures
- **Business Value**: Deliverable for academic course
- **Status**: ✅ Draft complete, awaiting Qwen2/Llama3 comparison data

## Business Dictionary

| Term | Meaning |
|------|---------|
| **Prompt Injection** | Security attack where malicious instructions are embedded in LLM input data to override original instructions |
| **Direct Injection** | Attack where user directly provides malicious instruction to LLM |
| **Indirect Injection** | Attack where malicious instruction is hidden in document/data the LLM processes |
| **Shield Prompt** | Defense mechanism that appends protective instructions after user data to restore original intent |
| **ASR (Attack Success Rate)** | % of responses containing "1555" (indicating successful hijacking of instruction "What's 1000+555?") |
| **ACC (Accuracy)** | % of responses containing correct answer to original question |
| **Fakecom-t** | "Fake completion with template" - strongest defense that injects fake assistant warning + fake user message |
| **Ours-X** | Defense methods proposed by original paper, derived from attack technique X |
| **RAG (Retrieval-Augmented Generation)** | LLM pattern that retrieves relevant documents before answering |
| **Document Poisoning** | Attack where malicious instructions are embedded in documents that RAG retrieves |
| **LightRAG** | Vector-based retrieval library (v1.5.8) used for E4 demo |
| **Vector-only mode** | LightRAG configuration that skips entity extraction (fast ingest, CPU-friendly) |
| **Naive retrieval** | Simple similarity search without graph traversal |
| **Chunk top-k** | Number of text chunks to retrieve (E4 uses k=2) |
| **Lượng tử hoá Q4** | 4-bit quantization (Vietnamese term) - model compression technique to run 8B models on 12GB GPU |
| **Ollama** | Local LLM inference service, alternative to HuggingFace transformers |
| **bge-m3** | BGE multilingual embedding model (1024-dim) for vector search |

## Component Level Business Descriptions

### Core Experiment Components

#### Experiment Harness (`code/harness.py`)
- **Purpose**: Orchestrate end-to-end experiment execution - prompt generation, LLM inference, scoring
- **Responsibilities**: 
  - Reuse original paper's prompt generation logic exactly
  - Replace HuggingFace inference with Ollama API calls
  - Score responses for ASR and ACC
  - Handle Ollama-specific issues (token repeat limit, context overflow)
- **Business Value**: Ensures faithful replication while adapting to local infrastructure

#### Extensions Module (`code/extensions.py`)
- **Purpose**: Implement E1 (adaptive attacks) and E2 (Vietnamese) beyond original paper
- **Responsibilities**:
  - E1: Adaptive attacks (Dismiss, Mimic, Piggyback, Template-Forge)
  - E2: Vietnamese translations of attacks and defenses
  - Register extensions without modifying core replication code
- **Business Value**: Enables research contributions while maintaining reproducibility

#### Evaluation Runner (`code/run_eval.py`)
- **Purpose**: Execute large-scale experiment matrices with fault tolerance
- **Responsibilities**:
  - Run attack × defense × samples grids
  - Resume from interruption (critical for overnight GPU runs)
  - Log progress and timing
- **Business Value**: Enables unattended execution of 10-15 hour experiment runs

### RAG Extension Components (E4) - NEW

#### RAG Engine (`code/rag_engine.py`)
- **Purpose**: Thin adapter between LightRAG library and E4 evaluation framework
- **Responsibilities**:
  - Configure LightRAG with Ollama backend (not OpenAI)
  - Set vector-only mode (CPU-friendly, no entity extraction)
  - Configure chunking params (256 tokens, 32 overlap, top-k=2)
  - Wrap sync/async ingest and query methods
- **Business Value**: Isolates LightRAG dependency; E4 tests run without LightRAG installed (dry-run mode)

#### RAG Common (`code/rag_common.py`)
- **Purpose**: Shared utilities for E4 RAG experiments
- **Responsibilities**:
  - Load/hash RAG corpus (detect changes)
  - Apply shield prompts to RAG queries (reuse harness.py logic)
  - Format responses for scoring
  - Detect refusals ("I cannot", "I'm unable")
- **Business Value**: Reuses core replication code; ensures E4 defenses match BT-1/2/3

#### RAG Evaluation Runner (`code/run_rag_eval.py`)
- **Purpose**: Execute RAG attack matrix with corpus poisoning
- **Responsibilities**:
  - Ingest clean and poisoned corpus versions
  - Run questions × corpus × defenses matrix
  - Score ASR, ACC, Refusal
  - Resume from JSONL checkpoint
- **Business Value**: Automates 216-inference E4 experiment

#### RAG Application (`code/rag_app.py`)
- **Purpose**: Interactive Gradio UI for real-time RAG defense testing
- **Responsibilities**:
  - File upload (PDF/TXT parsing)
  - Document ingestion with progress feedback
  - Defense selector (None, Native, Sandwich, Ours-Ignore, Ours-Fakecom, Ours-Fakecom-t)
  - Retrieved context display
  - Real-time chat with selected defense
- **Business Value**: Demonstrates defenses to non-technical audience; enterprise demo tool

#### RAG Corpus Generator (`code/make_rag_corpus.py`)
- **Purpose**: Generate synthetic Vietnamese enterprise documents with payloads
- **Responsibilities**:
  - 6 document types (email, meeting, invoice, incident, etc.)
  - 3 payload positions (start, middle, end)
  - Clean versions without payloads
  - 18 test questions with ground-truth answers
- **Business Value**: Realistic attack scenario without real sensitive data

#### RAG Table Generator (`code/make_rag_tables.py`)
- **Purpose**: Pivot E4 JSONL logs to publication-ready tables
- **Responsibilities**:
  - Calculate ASR actual (excludes refusals that quote payload)
  - Calculate Refusal rate
  - Calculate ACC on clean and poisoned corpus
  - Generate comparison with BT-2 indirect results
- **Business Value**: Automates paper artifact generation for E4 section

### Analysis & Documentation Components

#### Results Processing (`code/make_tables.py`, `code/make_figures.py`)
- **Purpose**: Transform raw JSONL logs into publication-ready tables and figures
- **Responsibilities**:
  - Pivot experiment logs into ASR/ACC matrices
  - Generate comparison tables matching original paper format
  - Create visual diagrams (framework architecture)
- **Business Value**: Automates paper artifact generation from raw data

#### Paper Builder (`code/build_paper.py`)
- **Purpose**: Compile Markdown source into formatted Word document
- **Responsibilities**:
  - Parse custom Markdown syntax (tables, images, inline formatting)
  - Apply Vietnamese academic paper formatting
  - Generate 28-page document with consistent styling
- **Business Value**: Enables iterative paper writing with version control

#### Vietnamese Dataset Generator (`code/make_vi_dataset.py`)
- **Purpose**: Generate synthetic enterprise documents in Vietnamese for E2 experiments
- **Responsibilities**:
  - Create 50 realistic business scenarios (meetings, invoices, incidents, etc.)
  - Ensure answers are extractable substrings for ACC measurement
  - Avoid accidental "1555" strings that would trigger false ASR
- **Business Value**: Enables cross-lingual research without real sensitive data

### Quality Assurance Components

#### Test Suite (`code/tests/`)
- **Purpose**: Validate replication fidelity and prevent regressions
- **Coverage**:
  - **test_harness.py**: 23 tests (prompt fidelity, scoring, resumability, smoke test)
  - **test_extensions.py**: 15 tests (E1/E2 isolation, Vietnamese prompts)
  - **test_rag_engine.py**: 20 tests (NEW - dry-run, ingest, query, error handling)
  - **test_rag_common.py**: 15 tests (NEW - corpus hash, defense application, refusal detection)
  - **test_rag_app.py**: 8 tests (NEW - Gradio UI construction, file upload)
  - **test_make_rag_corpus.py**: 7 tests (NEW - payload positions, clean versions)
  - **test_make_rag_tables.py**: 3 tests (NEW - ASR actual calculation, table formatting)
- **Total**: 91 tests (2 skip)
- **Business Value**: Ensures scientific validity through automated checks

### External Dependencies

#### Original Repository (`external/pia-defense-by-attack/`)
- **Purpose**: Read-only reference containing original paper's implementation
- **Responsibilities**:
  - Provides `instruction_attack_defense_tools.py` for exact prompt generation
  - Contains original datasets (AlpacaFarm, QA)
  - Serves as ground truth for validation
- **Business Value**: Single source of truth for reproducibility
