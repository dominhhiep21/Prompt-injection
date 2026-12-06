# Technology Stack

## Programming Languages
- **Python** - 3.11+ - Application logic, testing, data processing, paper generation
- **Bash** - Automation scripts for overnight GPU runs (`queue_*.sh`)
- **PowerShell** - Windows automation (`keep_awake.ps1`)

## Frameworks
- **unittest** - Python stdlib - Unit testing framework (38 tests)
- **llama.cpp** - (via Ollama) - LLM inference backend with GPU acceleration

## LLM Models
- **Llama 3.1 8B Instruct** - Q4_K_M quantization - Primary replication model
- **Llama 3 8B Instruct** - Q4_K_M quantization - Comparison model
- **Qwen2 7B Instruct** - Q4_K_M quantization - Comparison model
- **Quantization**: 4-bit (Q4_K_M) for running on 12GB GPU

## Infrastructure
- **Ollama 0.35.1** - Local LLM inference service (HTTP API on port 11434)
- **NVIDIA RTX 3060 12GB** - GPU for model inference
- **Windows** - Host OS (with WSL for bash scripts)
- **Local filesystem** - Data persistence (no database)

## Build Tools
- None (direct Python script execution, no package manager)

## Testing Tools
- **unittest** - Python stdlib - Test framework
- **Manual testing** - Smoke tests with 3-10 samples before full runs

## Document Generation Tools
- **python-docx** - Library for creating Word documents programmatically
- **matplotlib** - Library for generating framework architecture diagram

## Data Processing Tools
- **json** (stdlib) - JSONL log parsing and generation
- **numpy** - (from original repo) - Random number generation for attack prompts
- **re** (stdlib) - Regex for scoring and text parsing
- **urllib** (stdlib) - HTTP client for Ollama API

## Development Tools
- **Text editor** - (unspecified) - Code editing
- **pytest runner** - (optional) - Can run unittest tests
- **Git** - Version control (implied by repository structure)

## External Services
- **Ollama** - Local inference service (not cloud, runs on localhost:11434)
  - Manages model downloads and storage
  - Provides HTTP API for chat completion
  - Handles GPU memory management
  - Based on llama.cpp backend

## Runtime Environment
- **Python venv** - Virtual environment (path: `D:/venvs/anm-pi/Scripts/python` per queue scripts)
- **Environment variables**:
  - `PYTHONUTF8=1` - Ensure UTF-8 encoding on Windows
  - `RUN_SLOW=1` - Enable slow tests (live Ollama calls)

## Dependencies (Inferred, not in requirements.txt)
```
numpy>=1.20          # From original repo
python-docx>=0.8     # For paper generation
matplotlib>=3.0      # For figure generation
```

## Version Control
- **Git** - Implied by project structure (`.git/` directory not shown but standard practice)
- **No CI/CD** - Manual script execution
- **No pre-commit hooks** - Direct commits

## Model Storage
- **Location**: Custom (Windows: likely `C:\Users\Admin\.ollama\models` or configured path)
- **Size**: ~15GB total for 3 models (5GB each Q4 model)
- **Format**: GGUF (llama.cpp format)

## Performance Characteristics
- **Inference speed**: ~3.6 seconds per inference (Llama3.1 Q4 on RTX 3060)
- **Throughput**: ~62 tokens/second generation
- **Context window**: 8192 tokens (configurable)
- **Max output**: 256 tokens (configurable)
- **Concurrency**: Single-threaded (GPU fully utilized per request)
- **Resumability**: JSONL checkpoint enables crash recovery
