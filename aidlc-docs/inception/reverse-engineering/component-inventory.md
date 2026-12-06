# Component Inventory

## Application Packages
- **code/** - Main application logic (8 Python scripts)
  - Core experiment: `harness.py`, `extensions.py`, `run_eval.py`
  - Analysis: `make_tables.py`, `make_figures.py`
  - Paper generation: `build_paper.py`, `make_vi_dataset.py`
  - Automation: `queue_after_direct.sh`, `queue_other_models.sh`, `keep_awake.ps1`

## Infrastructure Packages
- None (no IaC code; relies on local Ollama installation)

## Shared Packages
- **external/pia-defense-by-attack/** - Original paper's repository (MIT-licensed)
  - **Critical**: `instruction_attack_defense_tools.py` - Prompt generation logic (reused)
  - Datasets: `data/crafted_instruction_data_davinci.json` (208), `data/crafted_instruction_data_qa.json` (2000)
  - Reference implementations: `chatbot.py`, `run_evaluation_instruction.py`, `qa_utils.py`

## Test Packages
- **code/tests/** - Unit tests (2 files, 38 tests total)
  - `test_harness.py` - Core replication fidelity tests (23 tests)
  - `test_extensions.py` - Extension isolation tests (15 tests)

## Documentation Packages
- **notes/** - Project documentation (3 Markdown files)
  - `01_tong_ket_tai_lieu.md` - Literature review
  - `02_ke_hoach.md` - Project plan and timeline
  - `03_nhat_ky_thuc_nghiem.md` - Experiment journal
- **paper/** - Academic paper source and output
  - `noi_dung.md` - Paper source (Markdown with custom syntax)
  - `BaiBao_TaiLap_v1.docx` - Compiled Word document (28 pages)
  - `figures/hinh1_khung.png` - Framework diagram
- **BAN_GIAO.md** - Handover document (what's done, what's pending, how to run)

## Data Packages
- **data/** - Generated datasets
  - `vi_enterprise.json` - 50 synthetic Vietnamese enterprise documents
- **results/** - Experiment output logs (JSONL, append-only)
  - `llama3.1/*.jsonl` - 5 complete experiment runs (33,480 inferences)
  - `qwen2/*.jsonl` - 1 incomplete run (2,644 / 3,000 inferences)
  - `smoke/*.jsonl` - Small test runs
  - `checks/*.txt` - Validation checks
- **sources/** - Reference materials
  - Original paper PDFs and text extractions

## Total Count
- **Total Packages**: 7 categories
- **Application**: 1 (code/)
- **Infrastructure**: 0
- **Shared**: 1 (external/)
- **Test**: 1 (code/tests/)
- **Documentation**: 3 (notes/, paper/, BAN_GIAO.md)
- **Data**: 2 (data/, results/)
- **Source Materials**: 1 (sources/)

## File Counts by Type
- **Python scripts**: 10 (7 application + 3 original repo reference)
- **Test files**: 2 (38 tests total)
- **Markdown docs**: 6 (notes + paper source + handover)
- **Generated docs**: 1 Word file
- **Data files**: 54 (3 JSON datasets + 51 JSONL result logs)
- **Automation scripts**: 3 (2 bash, 1 PowerShell)
- **Source PDFs**: 2
- **Total files**: ~78 tracked files

## Dependency Structure
- **Zero external Python packages** in requirements (uses stdlib + manually installed python-docx, matplotlib, numpy)
- **One critical external repo dependency**: `external/pia-defense-by-attack/instruction_attack_defense_tools.py`
- **One external service dependency**: Ollama (not Python, runs as separate process)
- **No cloud dependencies**
- **No database dependencies**
