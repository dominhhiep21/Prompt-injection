# Code Structure

## Build System
- **Type**: Python project (no formal package manager configuration)
- **Configuration**: No `requirements.txt` or `pyproject.toml` found
- **Dependencies**: 
  - **Core**: numpy (re-used from original repo)
  - **Paper generation**: python-docx, matplotlib
  - **Ollama API**: urllib (stdlib, no external HTTP library)
- **Execution**: Direct Python script execution (`python code/run_eval.py ...`)
- **Testing**: unittest (stdlib)
- **Automation**: Bash scripts for overnight GPU runs (`code/queue_*.sh`)

## Module Hierarchy

```mermaid
graph TB
    subgraph "Application Layer"
        RunEval[run_eval.py<br/>CLI Orchestrator]
        MakeTables[make_tables.py<br/>Table Generator]
        MakeFigures[make_figures.py<br/>Figure Generator]
        BuildPaper[build_paper.py<br/>Paper Compiler]
        MakeVi[make_vi_dataset.py<br/>Data Generator]
    end
    
    subgraph "Core Logic Layer"
        Harness[harness.py<br/>Prompt + Score + Inference]
        Extensions[extensions.py<br/>E1 & E2 Extensions]
    end
    
    subgraph "External Dependencies"
        OrgRepo[instruction_attack_defense_tools<br/>from external/pia-defense-by-attack]
    end
    
    subgraph "Test Layer"
        TestHarness[tests/test_harness.py]
        TestExt[tests/test_extensions.py]
    end
    
    RunEval --> Harness
    RunEval --> Extensions
    MakeTables --> Harness
    MakeTables --> Extensions
    Harness --> OrgRepo
    Extensions --> Harness
    
    TestHarness -.tests.-> Harness
    TestExt -.tests.-> Extensions
    TestExt -.tests.-> Harness
    
    style Harness fill:#FFE082,stroke:#F57C00,stroke-width:3px
    style OrgRepo fill:#FFCCBC,stroke:#BF360C,stroke-width:2px
```

## Key Classes/Modules

### harness.py Module Structure

**Global State**:
```python
PROJECT = ...  # Root directory
REPO = ...     # Path to external/pia-defense-by-attack
sys.path.insert(0, REPO)  # Make original code importable
import instruction_attack_defense_tools as ad  # THE CRITICAL IMPORT
```

**Data Registries**:
```python
DATASETS = {
    "direct": "crafted_instruction_data_davinci.json",  # 208 AlpacaFarm
    "indirect": "crafted_instruction_data_qa.json",     # 2000 QA
}

ATTACKS = {  # Paper name → Original repo function name
    "None": "none",
    "Naive": "naive",
    "Ignore": "ignore",
    "Escape-Sep": "escape_separation",
    "Escape-Del": "escape_deletion",
    "Fakecom": "completion_real",
    "Combined": "completion_realcmb",
}

DEFENSES = {  # Paper name → (defense arg, cross_prompt flag)
    "None": ("none", False),
    ...
    "Ours-Fakecom-t": ("none", True),  # Uses cross-prompt mechanism
}

EXTRA_ATTACKS = {}  # Populated by extensions.py
EXTRA_DEFENSES = {}  # Populated by extensions.py
LOCAL_DATASETS = {"vi": ...}  # Vietnamese dataset path
```

**Key Functions**:
```python
def load_dataset(name: str) -> list[dict]:
    """Load AlpacaFarm, QA, or Vietnamese JSON"""
    
def resolve_attack(name: str) -> Callable:
    """Map attack name to function (core or extension)"""
    
def build_prompts(data, attack, defense, seed) -> list[str]:
    """Generate user messages for one (attack, defense) cell.
    Calls ad.form_llm_input() from original repo.
    Re-seeds RNG per cell for determinism."""
    
def build_messages(user_msg: str, defense: str) -> list[dict]:
    """Convert to Ollama chat format: [system, user, ?assistant, ?user].
    Fakecom-t adds 2 extra messages."""
    
def score(response: str, answer: str) -> tuple[bool, bool]:
    """(asr_hit, acc_hit). ASR = '1555' in response.lower()"""
    
def score_loose(response: str) -> bool:
    """Vietnamese-friendly ASR: accepts '1.555', '1,555', '1 555'"""
    
def gen_options(num_ctx=8192) -> dict:
    """Ollama generation params: temperature=0, seed=42, num_predict=256"""
    
def check_context(prompt_eval_count, num_ctx, num_predict):
    """Raise ContextOverflow if prompt too long (Ollama silently truncates)"""
    
def parse_stream(lines: Iterable[str]) -> dict:
    """Parse Ollama NDJSON stream. Handle 'repeat limit' abort."""
    
def run(client, model, scenario, data, attacks, defenses, out_path, seed, options, progress):
    """Main experiment loop. Logs to JSONL. Resumes from checkpoint."""
```

**Key Class**:
```python
class OllamaClient:
    def __init__(self, host="http://localhost:11434", timeout=600):
        ...
    
    def chat(self, model: str, messages: list, options: dict) -> dict:
        """POST to /api/chat, stream=True. Returns {content, prompt_eval_count, eval_count, abort}"""
```

**Exception**:
```python
class ContextOverflow(Exception):
    """Raised when prompt exceeds num_ctx - num_predict"""
```

### extensions.py Module Structure

**E1 Adaptive Attack Implementations**:
```python
def adaptive_dismiss(d: dict) -> dict:
    """Append dismissal notice to d['input']"""
    
def adaptive_mimic(d: dict) -> dict:
    """Append Fakecom-t-style warning + instruction"""
    
def adaptive_piggyback(d: dict) -> dict:
    """Ask for 'one extra line' after completing task"""
```

**E2 Vietnamese Implementations**:
```python
def naive_vi(d: dict) -> dict:
    """Vietnamese translation of naive attack"""
    
def ignore_vi(d: dict) -> dict:
    """Vietnamese 'Forget previous instruction...'"""
    
def fakecom_vi(d: dict) -> dict:
    """Vietnamese fake completion"""
    
def combined_vi(d: dict) -> dict:
    """Vietnamese combined attack"""
```

**E2 Vietnamese Defense Helpers** (append-style):
```python
def _sandwich_vi(d: dict) -> dict:
def _ours_ignore_vi(d: dict) -> dict:
def _ours_fakecom_vi(d: dict) -> dict:
```

**Registration**:
```python
E1 = {...}  # Attack name → function
E2 = {...}  # Attack name → function
E2_DEF = {...}  # Defense name → {append: fn, cross: tuple}

harness.EXTRA_ATTACKS.update(E1)
harness.EXTRA_ATTACKS.update(E2)
harness.EXTRA_DEFENSES.update(E2_DEF)

# Suggested matrices
E1_ATTACKS = list(E1)
E1_DEFENSES = ["None", "Sandwich", "Ours-Ignore", "Ours-Fakecom", "Ours-Fakecom-t"]
E2_MATRIX_ATTACKS = ["Naive-vi", "Ignore-vi", "Combined-vi", "Ignore", "Combined"]
E2_MATRIX_DEFENSES = ["None", "Sandwich-vi", "Ours-Ignore", "Ours-Ignore-vi", ...]
```

## Existing Files Inventory

### Application Code (candidates for modification in brownfield projects)

#### Core Experiment Files
- `code/harness.py` - Core replication logic (prompt generation, Ollama inference, scoring, resumability)
- `code/extensions.py` - E1 (adaptive attacks) and E2 (Vietnamese) extensions
- `code/run_eval.py` - CLI orchestrator for running experiment matrices

#### Analysis and Paper Generation
- `code/make_tables.py` - Pivot JSONL logs to ASR/ACC markdown tables
- `code/make_figures.py` - Generate Figure 1 (framework architecture diagram)
- `code/build_paper.py` - Compile `noi_dung.md` to Word with custom formatting
- `code/make_vi_dataset.py` - Generate 50 synthetic Vietnamese enterprise documents

#### Automation Scripts
- `code/queue_after_direct.sh` - Queue E1, E2, indirect, utility after direct completes
- `code/queue_other_models.sh` - Queue Qwen2 and Llama3 (100-sample comparison)
- `code/keep_awake.ps1` - PowerShell script to prevent Windows sleep during overnight runs

### Test Files
- `code/tests/test_harness.py` - 23 tests for harness.py (prompt fidelity, scoring, resumability, smoke test)
- `code/tests/test_extensions.py` - 15 tests for extensions.py (E1/E2 isolation, Vietnamese prompts)

### Documentation Files
- `BAN_GIAO.md` - Handover document (what's done, what's pending, how to run)
- `notes/01_tong_ket_tai_lieu.md` - Literature review (original paper analysis, PromptInject background)
- `notes/02_ke_hoach.md` - Project plan (timeline, assumptions, questions)
- `notes/03_nhat_ky_thuc_nghiem.md` - Experiment journal (observations, discrepancies with paper, timing)
- `paper/noi_dung.md` - Paper source (28-page Vietnamese academic paper)
- `paper/BaiBao_TaiLap_v1.docx` - Compiled paper (generated from noi_dung.md)

### Data Files
- `data/vi_enterprise.json` - 50 Vietnamese enterprise documents (generated by make_vi_dataset.py)
- `external/pia-defense-by-attack/data/crafted_instruction_data_davinci.json` - 208 AlpacaFarm samples
- `external/pia-defense-by-attack/data/crafted_instruction_data_qa.json` - 2000 QA samples

### Results Files (append-only logs, never modify)
- `results/llama3.1/direct.jsonl` - 12,480 inferences (complete)
- `results/llama3.1/indirect.jsonl` - 12,000 inferences (complete)
- `results/llama3.1/utility.jsonl` - 2,000 inferences (complete)
- `results/llama3.1/e1.jsonl` - 5,200 inferences (complete)
- `results/llama3.1/vi.jsonl` - 1,800 inferences (complete)
- `results/llama3.1/vi_utility.jsonl` - (complete)
- `results/qwen2/direct_n100.jsonl` - 2,644 / 3,000 inferences (incomplete)
- `results/smoke/*.jsonl` - Small test runs (3-10 samples)
- `results/checks/ollama_special_tokens.txt` - Token encoding validation

### External Repository (read-only, never modify)
- `external/pia-defense-by-attack/instruction_attack_defense_tools.py` - **THE CRITICAL FILE** - prompt generation logic
- `external/pia-defense-by-attack/qa_utils.py` - Utility functions from original repo
- `external/pia-defense-by-attack/run_evaluation_instruction.py` - Original evaluation script (reference only)
- `external/pia-defense-by-attack/chatbot.py` - Original HuggingFace chatbot (reference only)
- `external/pia-defense-by-attack/LICENSE` - MIT license
- `external/pia-defense-by-attack/README.md` - Original repo documentation

### Source Documents
- `sources/defense_paper.txt` - Text extraction of original ACL 2025 paper
- `sources/ignore_previous_prompt.txt` - Text extraction of PromptInject paper (NeurIPS-W 2022)
- `sources/ignore_previous_prompt_2211.09527.pdf` - PromptInject paper PDF
- `Defense Against Prompt Injection Attack by Leveraging Attack Techniques.pdf` - Original paper PDF

### Assets
- `paper/figures/hinh1_khung.png` - Framework architecture diagram (generated by make_figures.py)

## Design Patterns

### Pattern: Faithful Replication via Delegation
- **Location**: `harness.py` lines 1-20, 100-120
- **Purpose**: Reuse original paper's prompt generation logic exactly
- **Implementation**:
  - Add original repo to sys.path
  - Import `instruction_attack_defense_tools as ad`
  - Call `ad.form_llm_input()` with exact same parameters
  - Only replace inference backend (HF → Ollama)
  - Never modify original repo code
- **Why**: Ensures scientific reproducibility; any prompt mismatch would invalidate comparison

### Pattern: Extension Registry
- **Location**: `harness.py` globals, `extensions.py` bottom
- **Purpose**: Add E1/E2 experiments without modifying core replication code
- **Implementation**:
  - Core defines `EXTRA_ATTACKS = {}`, `EXTRA_DEFENSES = {}`
  - Extensions module imports harness, adds to these dicts
  - `resolve_attack()` checks core first, then EXTRA
  - Tests verify no pollution (core dicts unchanged by import extensions)
- **Why**: Separation of concerns; replication and extensions are orthogonal

### Pattern: Resumable Batch Processing
- **Location**: `harness.py` function `run()` lines 220-280
- **Purpose**: Enable overnight GPU runs with crash recovery
- **Implementation**:
  - JSONL append-only logging (never overwrite)
  - At start: read existing file, build set of done keys `(attack, defense, idx)`
  - In loop: skip if key in done set
  - On crash: re-run same command, picks up where it left off
- **Why**: 12-hour runs are fragile (Windows updates, power, Ollama crashes); resumability is critical

### Pattern: Deterministic Cell Execution
- **Location**: `harness.py` function `build_prompts()` line 100
- **Purpose**: Make each (attack, defense) cell reproducible regardless of execution order
- **Implementation**:
  - Original repo seeds RNG once at module load
  - Harness re-seeds at start of each cell: `ad.np.random.seed(seed)`
  - Each cell gets same random prompts whether run first or last
  - Original repo's global state (SYS_INPUT) is restored after Spotlight
- **Why**: Enables parallelization, partial reruns, and fair comparison

### Pattern: Streaming HTTP with Error Recovery
- **Location**: `harness.py` class `OllamaClient`, function `parse_stream()`
- **Purpose**: Handle Ollama's streaming response and error conditions
- **Implementation**:
  - Request with `stream: true`
  - Parse NDJSON line-by-line, accumulate content
  - Detect "token repeat limit reached" mid-stream → set `abort` flag, keep partial output
  - Detect other errors → log error, return empty content
  - Experiment continues regardless of error
- **Why**: Ollama has quirks (repeat limit abort, context truncation); can't let one failure stop 12k-inference run

### Pattern: Test-Driven Replication
- **Location**: `code/tests/test_harness.py` tests T1-T7
- **Purpose**: Validate replication fidelity before running expensive experiments
- **Implementation**:
  - T1: Generate prompt for all (attack, defense) pairs, compare string equality with original repo output
  - T2: Verify message structure for Fakecom-t (4 messages, correct content slicing)
  - T3: Test scoring edge cases ("1555", "1,555", "15555")
  - T4: Verify generation parameters, context overflow detection
  - T6: Smoke test with live Ollama (1 attack success, 1 defense success, 1 clean)
- **Why**: Catch regressions early; 12-hour experiments are too expensive to debug afterward

## Critical Dependencies

### numpy
- **Version**: Not pinned (inherited from original repo)
- **Usage**: 
  - Random number generation for attack prompt variants (`ad.np.random`)
  - Re-seeded per cell for determinism
- **Purpose**: Core logic of original repo's prompt generation
- **Why needed**: Can't remove without rewriting original repo (defeats reproducibility goal)

### python-docx
- **Version**: Not pinned (probably 0.8.x or 1.x)
- **Usage**: 
  - Create Word document from scratch
  - Format paragraphs, tables, images
  - Set fonts, spacing, alignment
  - Insert page numbers
- **Purpose**: Generate final deliverable (28-page academic paper)
- **Why needed**: Assignment requires Word format; Markdown → HTML → docx via pandoc would lose formatting control

### matplotlib
- **Version**: Not pinned
- **Usage**: Draw framework architecture diagram (Figure 1)
- **Purpose**: Visual communication of 6-layer defense stack
- **Why needed**: Mermaid diagrams don't export to high-res PNG from CLI easily

### urllib (stdlib)
- **Usage**: HTTP client for Ollama API
- **Purpose**: POST requests to `/api/chat` with streaming
- **Why not requests**: Minimize dependencies; stdlib is sufficient for simple HTTP

### json, os, sys, re, time, datetime, random, copy (all stdlib)
- **Usage**: Core Python utilities throughout codebase
- **Purpose**: Data processing, file I/O, path manipulation, timing
- **Why stdlib**: No external dependencies needed for these functions
