# Code Quality Assessment

## Test Coverage
- **Overall**: Good (core logic well-tested, ancillary scripts untested)
- **Unit Tests**: 38 tests across 2 files
  - `test_harness.py`: 23 tests covering prompt generation, scoring, resumability, Ollama integration
  - `test_extensions.py`: 15 tests covering E1/E2 isolation and correctness
- **Integration Tests**: 1 smoke test (marked @slow, requires live Ollama)
- **Coverage by Component**:
  - ✅ **harness.py**: Well-tested (prompt fidelity T1, scoring T3, resumability T5, context overflow T4, smoke T6)
  - ✅ **extensions.py**: Well-tested (isolation, Vietnamese prompts, adaptive attacks)
  - ❌ **make_tables.py**: Partial (output format tested in T7, pivot logic untested)
  - ❌ **make_figures.py**: Untested
  - ❌ **build_paper.py**: Untested (manual visual verification only)
  - ❌ **make_vi_dataset.py**: Untested (manual inspection of output)
  - ❌ **run_eval.py**: Untested (CLI orchestrator, tested manually)

## Code Quality Indicators

### Linting
- **Status**: Not configured
- **No `.pylintrc`, `.flake8`, or `pyproject.toml` with tool config**
- **Observation**: Code appears clean (consistent naming, no obvious PEP 8 violations)
- **Recommendation**: Add `ruff` or `flake8` to catch issues early

### Code Style
- **Consistency**: Good
  - Consistent naming: snake_case for functions/variables, UPPER_CASE for constants
  - Consistent indentation (4 spaces)
  - Docstrings at module level (triple-quoted, describes purpose)
  - Minimal inline comments (code is self-documenting)
- **Type Hints**: Sparse
  - Some function signatures have hints (e.g., `def load_dataset(name: str) -> list[dict]`)
  - Most functions lack type hints
  - No type checking configured (`mypy` not used)

### Documentation
- **Quality**: Good overall
  - **Excellent**: Module-level docstrings in every Python file (purpose, usage, example commands)
  - **Good**: Extensive Markdown documentation (notes/, BAN_GIAO.md, paper/)
  - **Fair**: Inline comments minimal (relies on readable code)
  - **Missing**: No API reference documentation (would help external contributors)
  - **Missing**: No architecture diagrams in code (only in reverse-engineering docs now)

### Error Handling
- **Status**: Pragmatic (fail-soft for experiments, fail-hard for setup errors)
- **Good patterns**:
  - Try/except around Ollama calls → log error, continue experiment
  - `ContextOverflow` exception for explicit context window checks
  - `parse_stream()` handles "repeat limit" mid-stream
  - Resumability via done-key set (crash-resistant)
- **Missing**:
  - No validation of Ollama service availability before starting 12-hour run
  - No explicit timeout handling (relies on urllib default)
  - No retry logic for transient Ollama errors

### Code Organization
- **Strengths**:
  - Clear separation: core (harness) vs extensions vs analysis vs paper generation
  - Extension registry pattern keeps core clean
  - Single-responsibility modules (each .py file has one clear purpose)
- **Weaknesses**:
  - `harness.py` is 280 lines (acceptable but on larger side)
  - `build_paper.py` is 200+ lines of parsing/formatting logic (could extract markdown parser)
  - Global state in original repo (`ad.SYS_INPUT`) requires careful restore after Spotlight

## Technical Debt

### High Priority
1. **No Ollama health check before experiment start**
   - **Issue**: 12-hour runs can fail immediately if Ollama not running
   - **Fix**: Add `client.chat()` smoke test with 1 sample at start of `run_eval.py`
   - **Impact**: High (prevents wasted time)

2. **Hardcoded Python path in queue scripts**
   - **Issue**: `P=/d/venvs/anm-pi/Scripts/python` machine-specific
   - **Fix**: Use `#!/usr/bin/env python` shebang or detect venv automatically
   - **Impact**: Medium (breaks on other machines)

3. **No requirements.txt**
   - **Issue**: New contributors must manually figure out dependencies
   - **Fix**: Add `requirements.txt` with `numpy`, `python-docx`, `matplotlib`
   - **Impact**: Medium (onboarding friction)

### Medium Priority
4. **Duplicate code in queue scripts**
   - **Issue**: `queue_after_direct.sh` and `queue_other_models.sh` have similar structure
   - **Fix**: Extract common queue-running logic to shared function
   - **Impact**: Low (maintainability)

5. **No logging framework**
   - **Issue**: Progress prints to stdout, no log file rotation
   - **Fix**: Use `logging` module with file handler
   - **Impact**: Low (debugging 12-hour runs)

6. **build_paper.py parsing is fragile**
   - **Issue**: Custom Markdown parser with regex, edge cases likely
   - **Fix**: Use established Markdown parser (mistletoe, markdown-it-py)
   - **Impact**: Low (current code works for this paper)

### Low Priority
7. **No type checking**
   - **Issue**: Runtime type errors possible
   - **Fix**: Add `mypy` and gradually add type hints
   - **Impact**: Low (code is small, manually verified)

8. **Test suite is slow with live Ollama**
   - **Issue**: One test requires Ollama (marked @slow), skipped by default
   - **Fix**: Mock Ollama API responses for faster tests
   - **Impact**: Low (38 tests run in <1s without @slow)

## Patterns and Anti-patterns

### Good Patterns
1. **Test-Driven Replication (T1-T7)**
   - Write tests that compare with original repo before running expensive experiments
   - Catches regressions early
   
2. **Extension Registry**
   - `EXTRA_ATTACKS`, `EXTRA_DEFENSES` allow extensions without modifying core
   - Clean separation of concerns
   
3. **Resumable Batch Processing**
   - JSONL append-only logging with done-key set
   - Crash recovery for 12-hour runs
   
4. **Deterministic Cell Execution**
   - Re-seed RNG per (attack, defense) cell
   - Makes cells independent of execution order
   
5. **Separation of Data and Code**
   - Datasets in `data/`, results in `results/`, original repo in `external/`
   - Clear boundaries

### Anti-patterns
1. **Global State Mutation in Original Repo**
   - **Issue**: `ad.SYS_INPUT` is modified by Spotlight defense
   - **Mitigation**: harness saves and restores it
   - **Why tolerated**: Original repo design; can't change without breaking reproducibility
   
2. **Hardcoded Paths in Automation Scripts**
   - **Issue**: `P=/d/venvs/anm-pi/Scripts/python` machine-specific
   - **Why tolerated**: Quick personal research project; documented in BAN_GIAO.md
   
3. **No Explicit Dependency Management**
   - **Issue**: No `requirements.txt`, dependencies in prose documentation
   - **Why tolerated**: Only 3 external packages, easy to install manually
   
4. **Custom Markdown Parser Instead of Library**
   - **Issue**: `build_paper.py` has 200 lines of regex-based parsing
   - **Why tolerated**: Works for this specific paper format; established parsers harder to customize

5. **Mixed Concerns in harness.py**
   - **Issue**: One module handles prompt generation, inference, scoring, logging
   - **Why tolerated**: Keeps related logic together; splitting would need passing many parameters

## Security Considerations

### Positive
- **No external network calls** (all local)
- **No credential handling** (Ollama is unauthenticated localhost)
- **No user input sanitization needed** (automated batch processing)
- **Read-only original repo** (never modified)

### Concerns
1. **Code Injection via Data**
   - **Issue**: Vietnamese dataset generator uses `eval()` equivalents in f-strings - WAIT NO, it doesn't - false alarm
   - **Actual Status**: Data generation uses only string interpolation, no eval
   
2. **JSONL Parsing of Untrusted Data**
   - **Issue**: Resumability reads JSONL from disk, truncated lines could cause issues
   - **Mitigation**: Try/except around json.loads(), continues on error
   
3. **No Input Validation on CLI Args**
   - **Issue**: `run_eval.py` doesn't validate `--model`, `--out` paths
   - **Impact**: Low (tool for researchers, not production)

## Recommendations

### Immediate (Before Next Experiment Run)
1. ✅ Add Ollama health check to run_eval.py
2. ✅ Create requirements.txt
3. ✅ Document hardcoded path issue in queue scripts

### Short-term (Next Week)
4. Add logging framework (replace print statements)
5. Extract common queue logic from bash scripts
6. Add mypy type checking (gradual adoption)

### Long-term (If Project Continues)
7. Mock Ollama responses for faster test suite
8. Refactor build_paper.py to use established Markdown library
9. Split harness.py into smaller modules (prompts, inference, scoring, logging)
10. Add CI/CD (GitHub Actions) to run tests on push
