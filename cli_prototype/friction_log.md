# OVMS Installation Friction Log — Windows 11

**Date:** March 29, 2026
**Platform:** Windows 11, x86_64
**Goal:** Install OVMS bare metal and get inference working

## Step 1: Finding the right package

**Time spent:** 5 minutes
**Friction:** The releases page has 16 assets. Which one do I need?
- `ovms_windows_python_on.zip` vs `ovms_windows_python_off.zip` — what's the difference? Had to read docs to find out.
- No clear recommendation on which to pick for a first-time user.
- **An installer script would eliminate this choice entirely.**

## Step 2: Download and extract

**Time spent:** 3 minutes (124 MB download)
**Friction:** None — curl + unzip worked fine.

## Step 3: Running the binary

**Time spent:** 15 minutes debugging
**Friction (CRITICAL):**
- Running `ovms.exe` directly from Git Bash fails with `error while loading shared libraries: python312.dll: cannot open shared object file`
- The DLL exists in `python/` subfolder but the PATH isn't set
- Running `ovms.exe` from the same directory STILL fails with `openvino.dll: cannot open shared object file` — even though the DLL is literally in the same folder
- **You MUST run `setupvars.bat` or `setupvars.ps1` first** — but this only works in cmd/PowerShell, not Git Bash
- If you use Git Bash (common for developers), you have to manually set PATH
- The env vars don't persist across shell sessions — every new terminal requires re-running setupvars
- **This is exactly the pain the installer project would fix.**

## Step 4: Starting the server

**Time spent:** 2 minutes
**Friction:** The `--help` output is overwhelming. Dozens of flags. A first-time user has no idea what `--port`, `--rest_port`, `--model_name`, `--model_path` should be.
- Had to download a test model manually (two curl commands to specific URLs)
- Had to know the model repository structure (model files must be in `{model_path}/1/` subdirectory)
- **`ovms run model_name` would reduce this to zero configuration.**

## Step 5: Verifying it works

**Time spent:** 1 minute
**Friction:** Hit `http://localhost:8000/v2/health/ready` — returns empty response (no body, just 200 OK). Confusing — did it work? Had to check `/v1/config` instead to see the model is loaded.

## Total time: ~25 minutes

For a user who already knows what they're doing. A first-time user would spend 45-60 minutes.

## What an ideal experience would look like

```
# One command to install
curl -sSL install.ovms.ai | bash    # or: pip install ovms-cli

# One command to run
ovms run OpenVINO/Qwen3-8B-int4-ov --device CPU

# Automatic: download model, start server, open chat REPL
> Hello!
Assistant: Hello! How can I help you today?
```

That's what this GSoC project builds.
