# Reverse Engineering Metadata

**Analysis Date**: 2026-12-06T00:30:00Z
**Analyzer**: AI-DLC Reverse Engineering Agent
**Workspace**: c:\Users\Admin\Desktop\Các giải pháp an ninh mạng\Project
**Total Files Analyzed**: 78

## Artifacts Generated
- [x] business-overview.md
- [x] architecture.md
- [x] code-structure.md
- [x] api-documentation.md
- [x] component-inventory.md
- [x] technology-stack.md
- [x] dependencies.md
- [x] code-quality-assessment.md

## Analysis Summary

### Project Type
Research replication study - LLM security (prompt injection attacks and defenses)

### Primary Languages
- Python (10 scripts, 38 tests)
- Bash (2 automation scripts)
- PowerShell (1 automation script)

### Key Technologies
- Ollama (local LLM inference)
- Llama 3.1 / Llama 3 / Qwen2 models (Q4 quantized)
- Original ACL 2025 paper repository (critical dependency)

### Architecture Pattern
Batch processing pipeline with resumable execution:
1. Load datasets
2. Generate attack/defense prompts (reuse original repo logic)
3. Call Ollama for inference
4. Score responses (ASR/ACC)
5. Log to JSONL (append-only, crash-resistant)
6. Aggregate results to tables
7. Compile Markdown to Word paper

### Project Health
- ✅ **Core experiments complete** (33,480 inferences on Llama3.1)
- ⚠️ **Partial coverage on comparison models** (Qwen2 88% done, Llama3 not started)
- ✅ **Well-tested core logic** (38 unit tests, all passing)
- ✅ **Comprehensive documentation** (notes/, BAN_GIAO.md, paper draft)
- ⚠️ **Missing dependency management** (no requirements.txt)
- ⚠️ **Hardcoded paths in automation** (machine-specific)

### Critical Success Factors
1. **Replication fidelity**: Prompt generation matches original repo exactly (validated by tests)
2. **Crash recovery**: JSONL checkpoint enables resuming 12-hour GPU runs
3. **Extension isolation**: E1/E2 experiments don't pollute core replication code
4. **Scientific reproducibility**: All results traceable to raw JSONL logs

### Open Work Items
1. Complete Qwen2 experiments (356 inferences remaining)
2. Run Llama3 experiments (3,000 inferences)
3. Generate comparison tables and insert into paper
4. Fill 5 `[CẦN BỔ SUNG]` placeholders in paper draft
5. Final proofreading and formatting

### Recommended Next Steps
1. Resume queue_other_models.sh to complete Qwen2/Llama3
2. Run make_tables.py on completed results
3. Update paper/noi_dung.md with new tables
4. Run build_paper.py to regenerate Word document
5. Final review and submission
