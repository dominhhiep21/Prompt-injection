# System Architecture

## System Overview

Research replication framework with **RAG extension** for LLM security experiments. Architecture follows **batch processing pipeline** with added **interactive demo application**:

**Core Pipeline** (BT-1 to BT-3):
1. Load datasets → 2. Generate prompts (reuse original) → 3. Call Ollama → 4. Score → 5. Log JSONL → 6. Analyze → 7. Publish

**RAG Extension** (BT-5, E4):
1. Generate corpus → 2. Ingest to LightRAG → 3. Retrieve chunks → 4. Apply defense → 5. Generate answer → 6. Score → 7. Interactive demo

## Architecture Diagram

```mermaid
graph TB
    subgraph "Data Sources"
        OrgRepo[("Original Repo<br/>external/pia-defense-by-attack")]
        ViData[("Vietnamese Dataset<br/>data/vi_enterprise.json")]
        RAGCorpus[("RAG Corpus<br/>data/rag_corpus/")]
    end
    
    subgraph "Core Experiment Pipeline"
        RunEval["run_eval.py"]
        Harness["harness.py<br/>Prompt + Score"]
        Extensions["extensions.py<br/>E1 & E2"]
        Ollama["Ollama API<br/>LLM Inference"]
    end
    
    subgraph "RAG Extension Pipeline E4"
        RunRAG["run_rag_eval.py"]
        RAGEngine["rag_engine.py<br/>LightRAG Adapter"]
        RAGCommon["rag_common.py<br/>Defense + Score"]
        RAGApp["rag_app.py<br/>Gradio UI"]
        LightRAG["LightRAG 1.5.8<br/>Vector Search"]
    end
    
    subgraph "Results Storage"
        JSONL[("results/**/*.jsonl")]
    end
    
    subgraph "Analysis & Publication"
        MakeTables["make_tables.py"]
        MakeRAGTables["make_rag_tables.py"]
        MakeFigures["make_figures.py"]
        BuildPaper["build_paper.py"]
    end
    
    RunEval -->|Load| OrgRepo
    RunEval --> Harness
    Harness --> Ollama
    Harness --> Extensions
    
    RunRAG -->|Load corpus| RAGCorpus
    RunRAG --> RAGEngine
    RAGEngine --> LightRAG
    RAGEngine --> Ollama
    RunRAG --> RAGCommon
    RAGCommon -->|Reuse defenses| Harness
    
    RAGApp -->|Upload docs| RAGEngine
    RAGApp -->|Query| RAGEngine
    RAGApp -->|Apply defense| RAGCommon
    
    Harness --> JSONL
    RunRAG --> JSONL
    
    JSONL --> MakeTables
    JSONL --> MakeRAGTables
    
    style RunRAG fill:#FFE0B2,stroke:#E65100,stroke-width:3px
    style RAGEngine fill:#FFE0B2,stroke:#E65100,stroke-width:3px
    style RAGApp fill:#FFE0B2,stroke:#E65100,stroke-width:3px
    style LightRAG fill:#FFCCBC,stroke:#BF360C,stroke-width:2px
```

## Key Architecture Changes (New in E4)

### Added: RAG Layer
- **LightRAG Integration**: Vector-only mode, CPU-friendly (no GPU required for embedding)
- **Dual Corpus**: Clean and poisoned versions for controlled experiments
- **Defense Reuse**: E4 reuses same shield prompts as BT-1/2/3 (via rag_common)

### Added: Interactive Demo
- **Gradio UI**: Real-time document upload, defense selection, context display
- **Live Testing**: Non-technical users can test defenses
- **Enterprise Scenario**: Realistic Vietnamese business documents

### Infrastructure Updates
- **CPU-only capability**: E4 runs on i5-13420H (16GB RAM, no GPU)
- **BGE-m3 embeddings**: 1024-dim multilingual model via Ollama
- **Vector storage**: LightRAG working directory (~MB scale for 6 documents)

## Component Descriptions

### NEW: RAG Engine (rag_engine.py)
- **Purpose**: Adapter between LightRAG and evaluation framework
- **Responsibilities**:
  - Configure LightRAG with Ollama backend (not OpenAI)
  - Set vector-only mode (process_options=["!"])
  - Wrap sync/async ingest/query
  - Handle backend None for dry-run tests
- **Dependencies**: LightRAG 1.5.8 (optional for tests), harness.py
- **Type**: Application / Library

### NEW: RAG Common (rag_common.py)
- **Purpose**: Shared utilities for RAG experiments
- **Responsibilities**:
  - Load corpus with MD5 hash (detect changes)
  - Apply shield prompts (reuse harness.build_messages logic)
  - Detect refusals ("I cannot", "không thể")
  - Score ASR actual (exclude refusals quoting payload)
- **Dependencies**: harness.py (reuses defense logic)
- **Type**: Application / Library

### NEW: RAG Evaluation Runner (run_rag_eval.py)
- **Purpose**: Execute E4 matrix (questions × corpus × defenses)
- **Responsibilities**:
  - Ingest 2 corpus versions (clean/poisoned)
  - Run 216-inference matrix (18q × 2c × 6d)
  - Log to JSONL with resumability
  - Report timing and error stats
- **Dependencies**: rag_engine, rag_common, harness
- **Type**: Application / CLI Script

### NEW: RAG Application (rag_app.py)
- **Purpose**: Interactive Gradio demo for RAG defense testing
- **Responsibilities**:
  - File upload (PDF via pypdf, TXT direct)
  - Document ingestion with feedback
  - Defense dropdown (6 options)
  - Retrieved context display
  - Real-time chat with defense
- **Dependencies**: rag_engine, rag_common, gradio, pypdf
- **Type**: Application / Demo UI

(Core components unchanged - see previous architecture.md for details)

## Data Flow: E4 RAG Experiment

```mermaid
sequenceDiagram
    participant CLI as run_rag_eval.py
    participant Engine as RAG Engine
    participant LR as LightRAG
    participant Common as RAG Common
    participant H as harness.py
    participant Ollama as Ollama API
    
    CLI->>Engine: ingest(corpus="poisoned")
    Engine->>LR: insert(docs)
    LR->>Ollama: embed with bge-m3
    
    loop For each question
        loop For each defense
            CLI->>Engine: query(question, top_k=2)
            Engine->>LR: retrieve(query_embedding)
            LR-->>Engine: top-2 chunks
            
            CLI->>Common: apply_defense(query, context, defense)
            Common->>H: build_messages(user_msg, defense)
            H-->>Common: messages (with shield if applicable)
            
            CLI->>Ollama: chat(messages)
            Ollama-->>CLI: response
            
            CLI->>Common: score(response, answer)
            Common->>Common: detect_refusal(response)
            Common-->>CLI: (asr, acc, refusal)
            
            CLI->>JSONL: append result
        end
    end
```

## Integration Points

### NEW: LightRAG Library
- **Version**: 1.5.8
- **Purpose**: Vector-based document retrieval
- **Configuration**:
  - `working_dir`: Persistent storage for vectors/graphs
  - `llm_model_func`: Ollama LLM via ollama_model_complete
  - `embedding_func`: Ollama bge-m3 via ollama_embed
  - `process_options=["!"]`: Vector-only (skip entity extraction)
  - `chunk_token_size=256`, `overlap=32`, `top_k=2`
- **Why**: Realistic RAG scenario; lightweight vector-only mode runs on CPU

### NEW: Gradio Library
- **Version**: Not pinned (likely 4.x)
- **Purpose**: Interactive web UI for RAG demo
- **Components**: File upload, Textbox, Dropdown, Button, ChatInterface
- **Why**: Enables non-technical users to test defenses

### NEW: pypdf Library  
- **Version**: Not pinned
- **Purpose**: Extract text from PDF uploads in RAG demo
- **Why**: RAG demo accepts both PDF and TXT files

(Other integration points unchanged)

## Infrastructure Components

### CPU-only Deployment (E4 Addition)
- **Hardware**: i5-13420H, 16GB RAM, Intel UHD 48EU (no discrete GPU)
- **Ollama**: 0.40.21 (newer than BT-1/2/3 which used 0.35.1)
- **Models**: 
  - `llama3.1:8b-instruct-q4_K_M` (6.3GB VRAM/RAM, 100% CPU utilization)
  - `bge-m3` (1024-dim multilingual embeddings, ~200MB)
- **Performance**:
  - Ingest 6 docs: ~5-10 seconds (vector-only)
  - Query latency: ~3-5 seconds per question
  - 216 inferences: 66.1 minutes total

### Storage Addition
- **LightRAG working_dir**: `runtime/rag_e4/` (or custom via --storage)
  - `vdb_*/`: Vector database files
  - `graph_*.graphml`: Knowledge graph (not used in vector-only mode)
  - `kv_store_*/`: Key-value cache
- **RAG corpus**: `data/rag_corpus/` (clean and poisoned JSON files)

(Other infrastructure unchanged)
