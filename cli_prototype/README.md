# OVMS CLI Prototype

A proof-of-concept developer-friendly CLI wrapper for OpenVINO Model Server,
demonstrating the core idea of making OVMS as easy to use as `ollama run`.

## What This Demonstrates

This prototype wraps the OVMS binary with three commands:

```
python ovms_cli.py run --model resnet --model-path ./models/resnet50
python ovms_cli.py health
python ovms_cli.py models
```

### Commands

- **run**: Starts the OVMS server with a specified model, polls the health endpoint until ready, and reports loaded models
- **health**: Checks if OVMS is running and lists loaded models
- **models**: Shows a formatted table of all loaded models with version, state, and status

### Test Results (Windows 11, March 29 2026)

```
$ python ovms_cli.py health
OVMS is healthy on port 8000
Models loaded: resnet

$ python ovms_cli.py models
Model                Version    State           Status
-------------------------------------------------------
resnet               1          AVAILABLE       OK

$ python ovms_cli.py run --model resnet --model-path ./models/resnet50
OVMS is already running on port 8000.
Models loaded: resnet
```

### Friction Points Discovered

See [friction_log.md](friction_log.md) for the full installation friction documentation.

Key findings from installing OVMS on Windows 11:
1. 16 release assets with no clear guidance on which to pick
2. DLLs not found without running `setupvars` (doesn't work in Git Bash)
3. Environment variables don't persist across shell sessions
4. `--help` output is overwhelming for first-time users
5. Manual model download and directory structure requirement

These are exactly the problems the GSoC project would solve.

## Context

This prototype is part of my GSoC 2026 proposal for "OpenVINO Model Server: One-Command Installer and Developer Friendly CLI". The full project would extend this to include:

- `install-ovms.sh` / `install-ovms.ps1` (one-command installer)
- `ovms run` with HuggingFace model pulling
- `ovms models list|pull|search|info|rm`
- `ovms init` (interactive first-run wizard)
- Streaming chat REPL for LLM models
- Tests, docs, and pip packaging
