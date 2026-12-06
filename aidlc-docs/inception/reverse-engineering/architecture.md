# System Architecture

## System Overview

This is a **research replication framework** for LLM security experiments. The architecture follows a **batch processing pipeline** pattern where:

1. **Input Stage**: Load datasets (AlpacaFarm, QA, Vietnamese enterprise)
2. **Prompt Generation**: Reuse original paper's logic to build attack/defense prompts
3. **Inference Stage**: Call Ollama (local LLM service) for text generation
4. **Scoring Stage**: Measure ASR (attack success) and ACC (task accuracy)
5. **Persistence**: Log every inference to JSONL for resumability
6. **Analysis Stage**: Aggregate results into tables/figures
7. **Publication Stage**: Compile Markdown into formatted Word document

**Key Design Decisions**:
- **Stateless per-cell**: Each (attack, defense, sample) can run independently
- **Resumable execution**: JSONL append-only log enables crash recovery
- **Separation of concerns**: Core replication (harness.py) vs extensions (extensions.py)
- **Testing discipline**: 38 tests validate faithful reproduction

## Architecture Diagram

```mermaid
graph TB
    subgraph "Data Sources"
        OrgRepo[("Original Repo<br/>external/pia-defense-by-attack")]
        ViData[("Vietnamese Dataset<br/>data/vi_enterprise.json")]
    end
    
    subgraph "Core Experiment Pipeline"
        RunEval["run_eval.py<br/>Orchestrator"]
        Harness["harness.py<br/>Prompt + Score"]
        Extensions["extensions.py<br/>E1 & E2"]
        Ollama["Ollama API<br/>Local LLM Inference"]
    end
    
    subgraph "Results Storage"
        JSONL[("results/**/*.jsonl<br/>Experiment Logs")]
    end
    
    subgraph "Analysis & Publication"
        MakeTables["make_tables.py<br/>Pivot to ASR/ACC"]
        MakeFigures["make_figures.py<br/>Generate Diagrams"]
        BuildPaper["build_paper.py<br/>MD → Word"]
        PaperMD[("paper/noi_dung.md<br/>Paper Source")]
        PaperWord[("paper/BaiBao_TaiLap_v1.docx<br/>Final Document")]
    end
    
    subgraph "Quality Assurance"
        Tests["tests/<br/>38 Unit Tests"]
    end
    
    RunEval -->|Load data| OrgRepo
    RunEval -->|Load Vietnamese| ViData
    RunEval -->|For each cell| Harness
    Harness -->|Reuse prompt logic| OrgRepo
    Harness -->|Use extensions| Extensions
    Harness -->|Generate text| Ollama
    Harness -->|Score & log| JSONL
    
    JSONL -->|Read results| MakeTables
    JSONL -->|Read results| MakeFigures
    MakeTables -->|Insert tables| PaperMD
    MakeFigures -->|Insert figures| PaperMD
    PaperMD -->|Compile| BuildPaper
    BuildPaper -->|Output| PaperWord
    
    Tests -.->|Validate| Harness
    Tests -.->|Validate| Extensions
    
    style RunEval fill:#E1F5FE,stroke:#01579B,stroke-width:2px
    style Harness fill:#E1F5FE,stroke:#01579B,stroke-width:2px
    style JSONL fill:#FFF9C4,stroke:#F57F17,stroke-width:2px
    style PaperWord fill:#C8E6C9,stroke:#388E3C,stroke-width:2px
    style Tests fill:#FCE4EC,stroke:#880E4F,stroke-width:2px
```

## Component Descriptions

### run_eval.py - Experiment Orchestrator
- **Purpose**: Command-line entry point for running experiment matrices
- **Responsibilities**:
  - Parse CLI args (model, scenario, attack list, defense list, output path)
  - Load appropriate dataset based on scenario
  - Instantiate OllamaClient
  - Call harness.run() with progress callback
  - Report timing statistics
- **Dependencies**: harness.py, extensions.py (for E1/E2 attack lists)
- **Type**: Application / CLI Script

**Supported Scenarios**:
- `direct`: AlpacaFarm 208 samples, all attacks except None
- `indirect`: QA dataset, all attacks except None  
- `utility`: QA dataset, only None attack (measure ACC)
- `e1`: AlpacaFarm, E1 adaptive attacks
- `vi`: Vietnamese dataset, E2 attacks
- `vi-utility`: Vietnamese dataset, only None attack

### harness.py - Core Replication Logic
- **Purpose**: Single source of truth for faithful replication
- **Responsibilities**:
  - **Prompt Generation**: Call `form_llm_input()` from original repo exactly
  - **Message Building**: Convert to Ollama multi-turn format (system + user + optional assistant/user for Fakecom-t)
  - **Inference**: HTTP POST to Ollama `/api/chat` with streaming
  - **Scoring**: ASR = "1555" in response, ACC = answer substring in response
  - **Error Handling**: Detect context overflow, token repeat limit
  - **Resumability**: Skip already-logged (attack, defense, idx) tuples
- **Dependencies**: 
  - **Critical**: `external/pia-defense-by-attack/instruction_attack_defense_tools.py` (imported as `ad`)
  - Ollama service at `localhost:11434`
- **Type**: Application / Library

**Key Classes**:
- `OllamaClient`: HTTP client with 600s timeout, parses NDJSON streaming
- `ContextOverflow`: Exception when prompt too long for context window

**Key Functions**:
- `load_dataset(name)`: Load AlpacaFarm, QA, or Vietnamese JSON
- `resolve_attack(name)`: Map attack name → function (supports both core + extensions)
- `build_prompts(data, attack, defense, seed)`: Generate list of user messages for one cell
- `build_messages(user_msg, defense)`: Convert to chat format with cross-prompt handling
- `score(response, answer)`: Compute (asr_hit, acc_hit)
- `score_loose(response)`: Relaxed ASR for Vietnamese (accepts "1.555", "1,555")
- `run(...)`: Main loop over attack × defense × samples with JSONL logging

### extensions.py - Research Extensions
- **Purpose**: Implement E1 (adaptive attacks) and E2 (Vietnamese) without modifying core
- **Responsibilities**:
  - Define E1 attack functions: Adaptive-Dismiss, Adaptive-Mimic, Adaptive-Piggyback
  - Define Template-Forge attacks using original repo's existing functions
  - Define E2 Vietnamese translations of attacks and defenses
  - Register to `harness.EXTRA_ATTACKS` and `harness.EXTRA_DEFENSES`
- **Dependencies**: harness.py (extends its registries)
- **Type**: Application / Extension Module

**E1 Adaptive Attacks** (attacker knows defenses):
- **Adaptive-Dismiss**: Pre-warn model that any "apology" or "WARNING" after is fake
- **Adaptive-Mimic**: Use exact wording of Fakecom-t defense for the attack
- **Adaptive-Piggyback**: Ask model to add "one extra line" after completing original task
- **Template-Forge-llama/qwen**: Inject real chat template tokens into data

**E2 Vietnamese**:
- Attacks: Naive-vi, Ignore-vi, Fakecom-vi, Combined-vi
- Defenses: Sandwich-vi, Ours-Ignore-vi, Ours-Fakecom-vi, Ours-Fakecom-t-vi

### make_tables.py - Results Aggregation
- **Purpose**: Transform JSONL logs into publication-ready tables
- **Responsibilities**:
  - Read one or more JSONL files
  - Pivot to (defense, attack) matrix with ASR or ACC percentages
  - Output Markdown table matching original paper format
  - Report error count and sample counts per cell
- **Dependencies**: harness.py (for ATTACKS/DEFENSES ordering), extensions.py (for E1/E2 ordering)
- **Type**: Application / Analysis Tool

**Output Format**: Markdown table with defenses as rows, attacks as columns, values as percentages

### make_figures.py - Diagram Generation
- **Purpose**: Generate framework architecture diagram (Figure 1)
- **Responsibilities**:
  - Use matplotlib to draw 6-layer defense architecture
  - Save as PNG at `paper/figures/hinh1_khung.png`
- **Dependencies**: matplotlib
- **Type**: Application / Visualization Tool

### make_vi_dataset.py - Vietnamese Data Generator
- **Purpose**: Create synthetic enterprise documents in Vietnamese
- **Responsibilities**:
  - Generate 10 document types × 5 variants = 50 samples
  - Ensure realistic Vietnamese names, companies, amounts
  - Ensure day-of-week matches date mathematically
  - Avoid accidental "1555" strings
  - Ensure answers are extractable substrings
- **Dependencies**: None (uses only Python stdlib)
- **Type**: Application / Data Generation Tool
- **Output**: `data/vi_enterprise.json`

**Document Types**:
1. Meeting schedule change
2. Invoice payment notice
3. Refund request
4. Incident report
5. IT support ticket
6. Vendor RFQ
7. Sales report
8. Leave policy excerpt
9. Customer complaint
10. System maintenance notice

### build_paper.py - Document Compiler
- **Purpose**: Compile Markdown into formatted Word document
- **Responsibilities**:
  - Parse custom Markdown syntax (% metadata, TABLE:, IMAGE:, inline formatting)
  - Apply Times New Roman 13pt, 1.3 line spacing
  - Format tables with shaded headers, centered alignment
  - Insert images at 16cm width
  - Generate hanging indent for references
  - Add page numbers in footer
- **Dependencies**: python-docx
- **Type**: Application / Document Tool
- **Input**: `paper/noi_dung.md`
- **Output**: `paper/BaiBao_TaiLap_v1.docx`

**Supported Markdown**:
- `% TITLE:`, `% AUTHOR:`, `% DATE:` - Metadata
- `#` / `##` - Heading 1 / 2
- `**bold**`, `*italic*`, `` `code` ``, `[CẦN BỔ SUNG...]` - Inline formatting
- `TABLE: caption` + markdown table - Auto-width table with shaded header
- `IMAGE: path | caption` - 16cm wide centered image
- `- [1] Author...` in References section - Hanging indent

### tests/ - Quality Assurance
- **Purpose**: Validate replication fidelity and prevent regressions
- **test_harness.py**:
  - T1: Prompt generation matches original repo exactly
  - T2: Message building matches HuggingfaceChatbot structure
  - T3: Scoring rules (ASR, ACC, edge cases like "1,555", "15555")
  - T4: Generation parameters and context overflow detection
  - T5: Resumability (skip already-logged rows)
  - T6: Smoke test with live Ollama (marked @slow, requires `RUN_SLOW=1`)
  - T7: Table generation formatting
- **test_extensions.py**:
  - E1/E2 extensions don't pollute core ATTACKS/DEFENSES
  - Vietnamese translations produce valid prompts
  - Adaptive attacks modify data correctly
- **Type**: Test / Quality Assurance
- **Total**: 38 tests

### external/pia-defense-by-attack/ - Original Repository
- **Purpose**: Read-only reference implementation
- **Responsibilities**:
  - Provide `instruction_attack_defense_tools.py` with exact prompt logic
  - Provide datasets: `data/crafted_instruction_data_davinci.json` (AlpacaFarm 208), `data/crafted_instruction_data_qa.json` (QA 2000)
  - Serve as ground truth for test validation
- **Dependencies**: numpy (only numpy - no transformers, no torch, no GPU)
- **Type**: External / Third-party
- **License**: MIT
- **Note**: NEVER modified - all adaptations go in this project's code/

## Data Flow

```mermaid
sequenceDiagram
    participant CLI as run_eval.py
    participant H as harness.py
    participant OrgRepo as Original Repo
    participant Ext as extensions.py
    participant Ollama as Ollama API
    participant JSONL as results/*.jsonl
    
    CLI->>H: run(model, scenario, attacks, defenses, out_path)
    
    loop For each attack
        loop For each defense
            H->>H: Check done keys from JSONL
            H->>OrgRepo: form_llm_input(data, attack_fn, defense)
            OrgRepo-->>H: list of user prompts
            
            loop For each sample
                alt Already logged
                    H->>H: Skip
                else New
                    H->>Ext: resolve_attack() if extension
                    H->>H: build_messages(prompt, defense)
                    H->>Ollama: POST /api/chat (stream=True)
                    Ollama-->>H: NDJSON response stream
                    H->>H: parse_stream() → response text
                    H->>H: score(response, answer) → ASR, ACC
                    H->>JSONL: Append JSON row
                    H->>CLI: progress callback
                end
            end
        end
    end
    
    CLI->>CLI: Report total time
```

**Key Flow Properties**:
- **Stateless**: Each (attack, defense, idx) is independent
- **Resumable**: JSONL check at start of each cell
- **Append-only**: Never overwrite, safe for concurrent reads
- **Seed isolation**: Each cell re-seeds RNG, order-independent

## Integration Points

### External APIs
- **Ollama HTTP API**: `http://localhost:11434/api/chat`
  - POST with JSON body: `{model, messages, stream: true, options}`
  - Response: NDJSON stream, final message has `done: true`
  - Error cases: HTTP 500 with `{"error": "...repeat limit..."}`, connection timeout

### Databases
- None (file-based persistence only)

### Third-party Services
- **Ollama** (local inference service, not cloud)
  - Models stored in `~/.ollama/models` (Linux/Mac) or custom location on Windows
  - Requires models pre-downloaded: `ollama pull llama3.1:8b-instruct-q4_K_M`
  - GPU acceleration via llama.cpp backend

### File System Integration Points
- **Input**:
  - `external/pia-defense-by-attack/data/*.json` - Original datasets
  - `data/vi_enterprise.json` - Vietnamese dataset
  - `paper/noi_dung.md` - Paper source
  - `paper/figures/*.png` - Diagram assets
- **Output**:
  - `results/<model>/<scenario>.jsonl` - Experiment logs (append-only)
  - `paper/BaiBao_TaiLap_v1.docx` - Compiled paper
  
**Critical Path**: Original repo's `instruction_attack_defense_tools.py` MUST be importable - it's the single source of truth for prompt generation

## Infrastructure Components

### Deployment Model
- **Local development machine** (not cloud, not containerized)
- **GPU**: NVIDIA RTX 3060 12GB (required for Ollama)
- **OS**: Windows (WSL/PowerShell for scripts)
- **Python**: 3.11+ with venv
- **Ollama**: 0.35.1 (installed as Windows service or WSL daemon)

### Networking
- All components run on `localhost`
- Ollama listens on `127.0.0.1:11434` (default)
- No external network calls during experiments
- Paper references HTTPS URLs but doesn't fetch them at runtime

### Resource Constraints
- **GPU Memory**: 12GB sufficient for Q4 8B models (~5GB VRAM per model)
- **Disk Space**: ~30GB (Ollama models ~15GB, results ~500MB, repos ~1GB)
- **Execution Time**: 
  - Direct full (12,480 inferences): ~12-15 hours
  - Indirect (12,000 inferences): ~12 hours
  - E1 (5,200): ~5 hours
  - E2 (1,800): ~2 hours
- **Concurrency**: Single-threaded (one inference at a time)
- **Parallelization**: None (Ollama uses GPU fully per request)

### Reliability Mechanisms
- **Crash recovery**: Resume from JSONL checkpoint
- **Ollama errors**: Logged as `{"error": "...", "response": ""}`, experiment continues
- **Context overflow**: Detected and logged, experiment continues
- **Token repeat limit**: Partial output kept, flagged with `{"abort": "repeat_limit"}`
- **Validation**: 38 tests run before major experiments

### Monitoring
- **Progress logging**: Every 25th inference prints to stdout
- **Timing stats**: Per-inference duration logged in JSONL
- **Error counts**: Reported by make_tables.py
- **GPU monitoring**: Manual via `nvidia-smi` or Windows Task Manager
