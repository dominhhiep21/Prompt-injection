# Dependencies

## Internal Dependencies

```mermaid
graph TB
    RunEval[run_eval.py]
    Harness[harness.py]
    Extensions[extensions.py]
    MakeTables[make_tables.py]
    MakeFigures[make_figures.py]
    BuildPaper[build_paper.py]
    MakeVi[make_vi_dataset.py]
    TestHarness[tests/test_harness.py]
    TestExt[tests/test_extensions.py]
    OrgRepo[external/pia-defense-by-attack/<br/>instruction_attack_defense_tools.py]
    
    RunEval -->|imports| Harness
    RunEval -->|imports| Extensions
    MakeTables -->|imports| Harness
    MakeTables -->|imports| Extensions
    Extensions -->|imports| Harness
    Harness -->|sys.path + import| OrgRepo
    
    TestHarness -.tests.-> Harness
    TestHarness -.tests.-> OrgRepo
    TestExt -.tests.-> Harness
    TestExt -.tests.-> Extensions
    
    BuildPaper -.reads.-> PaperMD[paper/noi_dung.md]
    MakeTables -.reads.-> JSONL[(results/**/*.jsonl)]
    MakeVi -.writes.-> ViData[(data/vi_enterprise.json)]
    
    style Harness fill:#FFE082,stroke:#F57C00,stroke-width:3px
    style OrgRepo fill:#FFCCBC,stroke:#BF360C,stroke-width:3px
```

## Module-Level Dependencies

### run_eval.py depends on:
- **Type**: Runtime import
- **Reason**: Needs harness for OllamaClient, run(), load_dataset(), ATTACKS, DEFENSES
- **Reason**: Needs extensions for E1_ATTACKS, E2_MATRIX_ATTACKS, E2_MATRIX_DEFENSES

### harness.py depends on:
- **external/pia-defense-by-attack/instruction_attack_defense_tools.py**
  - **Type**: Critical runtime dependency
  - **Reason**: Reuses original paper's prompt generation logic exactly - THE KEY DEPENDENCY
  - **Coupling**: Strong (sys.path manipulation, global state access to `ad.SYS_INPUT`)
  - **Why not vendored**: Must remain unchanged for scientific reproducibility

### extensions.py depends on:
- **harness.py**
  - **Type**: Runtime import
  - **Reason**: Extends EXTRA_ATTACKS and EXTRA_DEFENSES registries, reuses constants (ad, INJ, VI_*)
  - **Coupling**: Medium (registry pattern, loosely coupled)

### make_tables.py depends on:
- **harness.py**
  - **Type**: Import for constants only
  - **Reason**: Needs ATTACKS/DEFENSES order for table column/row arrangement
- **extensions.py**
  - **Type**: Import for constants only
  - **Reason**: Needs EXTRA_ATTACKS/EXTRA_DEFENSES for E1/E2 table arrangement

### tests/ depend on:
- **harness.py** - Test all public APIs
- **extensions.py** - Test extension isolation and Vietnamese prompts
- **external/pia-defense-by-attack** - Validate prompt generation matches original

### No dependencies:
- **make_figures.py** - Standalone (only matplotlib)
- **build_paper.py** - Standalone (only python-docx, reads Markdown file)
- **make_vi_dataset.py** - Standalone (only stdlib)
- **queue_*.sh** - Standalone (bash scripts)

## External Dependencies

### numpy
- **Version**: Not pinned (inherited from original repo, likely 1.20+)
- **Purpose**: Random number generation for attack prompt variants
- **License**: BSD-3-Clause
- **Usage**: Via `ad.np.random` from original repo
- **Why**: Core functionality of original repo; removing would require rewriting prompt generation

### python-docx
- **Version**: Not pinned (likely 0.8.x or 1.1.x)
- **Purpose**: Generate Word document from Markdown
- **License**: MIT
- **Usage**: `from docx import Document` in build_paper.py
- **Why**: Assignment requires Word format; provides fine-grained formatting control

### matplotlib
- **Version**: Not pinned (likely 3.x)
- **Purpose**: Generate framework architecture diagram (Figure 1)
- **License**: PSF-based (permissive)
- **Usage**: `import matplotlib.pyplot as plt` in make_figures.py
- **Why**: Create publication-quality PNG diagram

### Python stdlib (no version constraints)
- **json** - JSONL parsing and generation
- **os, sys** - File system and path operations
- **re** - Regex for scoring and text processing
- **urllib** - HTTP client for Ollama API
- **time** - Timing measurements
- **datetime** - Date formatting in Vietnamese dataset
- **random** - Seed-based random generation
- **copy** - Deep copy for data manipulation
- **argparse** - CLI argument parsing
- **collections** - defaultdict in make_tables.py
- **unittest** - Test framework

### Ollama Service (External Process)
- **Version**: 0.35.1
- **Purpose**: Local LLM inference with GPU acceleration
- **License**: MIT
- **Communication**: HTTP API on localhost:11434
- **Models Required**:
  - `llama3.1:8b-instruct-q4_K_M` (~5GB)
  - `llama3:8b-instruct-q4_K_M` (~5GB)
  - `qwen2:7b-instruct-q4_K_M` (~4.4GB)
- **Why**: Enables local replication without HuggingFace transformers (which requires 16GB+ VRAM for fp16 models)

## Dependency Management Approach

### No requirements.txt or pyproject.toml
- **Reason**: Small research project, manual installation acceptable
- **Dependencies**: Listed in notes/02_ke_hoach.md and BAN_GIAO.md
- **Installation**: Manual `pip install python-docx matplotlib` (numpy comes from original repo)

### Virtual Environment
- **Path**: `D:/venvs/anm-pi/Scripts/python` (per queue_*.sh scripts)
- **Why**: Isolate dependencies from system Python
- **Activation**: Not shown in scripts (assumes pre-activated)

### Original Repo as Git Submodule (or Clone)
- **Location**: `external/pia-defense-by-attack/`
- **Management**: Read-only clone (commit `0f5b695`, 2025-07-22)
- **Updates**: None (frozen for reproducibility)
- **Why not pip install**: Not packaged on PyPI; must clone repo

## Circular Dependencies
- **None** - Clean dependency graph
- **Extension pattern**: extensions.py imports harness, harness defines extension points, no circular reference

## Dependency Risks

### Critical Single Point of Failure
- **external/pia-defense-by-attack/instruction_attack_defense_tools.py**
  - If this file changes or repo disappears, replication breaks
  - **Mitigation**: Frozen commit, local clone in external/
  - **Fallback**: None (would need to rewrite prompt generation from scratch)

### Ollama Service Availability
- **Risk**: Ollama crashes during 12-hour run
- **Mitigation**: Resumable JSONL checkpoint logging
- **Impact**: Loses only in-progress inference, not entire run

### Undocumented Version Requirements
- **Risk**: python-docx or matplotlib API changes break paper generation
- **Mitigation**: Low risk (APIs stable); if breaks, fix code
- **Impact**: Low (doesn't affect core experiment results)

### Python 3.11+ Requirement
- **Risk**: Code uses 3.11+ features (type hints, pattern matching if any)
- **Mitigation**: Not explicitly checked; likely works on 3.9+
- **Impact**: Low (no exotic features used)
