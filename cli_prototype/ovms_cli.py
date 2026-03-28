"""
OVMS CLI Prototype — A developer-friendly wrapper for OpenVINO Model Server.

This is a proof-of-concept demonstrating the core idea of GSoC Project #19:
making OVMS as easy to use as `ollama run`.

Usage:
    python ovms_cli.py run --model resnet --model-path ./models/resnet50
    python ovms_cli.py health
    python ovms_cli.py models
"""

import subprocess
import sys
import time
import json
import os
import shutil
import argparse
import urllib.request
import urllib.error


OVMS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "server", "ovms")
)
OVMS_BIN = os.path.join(OVMS_DIR, "ovms.exe")
DEFAULT_REST_PORT = 8000
DEFAULT_GRPC_PORT = 9000


def check_health(port=DEFAULT_REST_PORT, timeout=2):
    """Check if OVMS is running and healthy."""
    try:
        req = urllib.request.urlopen(
            f"http://localhost:{port}/v2/health/ready", timeout=timeout
        )
        return req.status == 200
    except (urllib.error.URLError, ConnectionRefusedError, OSError):
        return False


def wait_for_ready(port=DEFAULT_REST_PORT, max_wait=60):
    """Poll health endpoint until server is ready."""
    print(f"Waiting for OVMS to be ready on port {port}...", end="", flush=True)
    start = time.time()
    while time.time() - start < max_wait:
        if check_health(port):
            elapsed = time.time() - start
            print(f" ready! ({elapsed:.1f}s)")
            return True
        print(".", end="", flush=True)
        time.sleep(1)
    print(" timeout!")
    return False


def get_models(port=DEFAULT_REST_PORT):
    """List models currently loaded in OVMS."""
    try:
        req = urllib.request.urlopen(f"http://localhost:{port}/v1/config", timeout=5)
        data = json.loads(req.read().decode())
        return data
    except (urllib.error.URLError, ConnectionRefusedError, json.JSONDecodeError):
        return None


def find_pwsh():
    """Find PowerShell 7 (pwsh) or Windows PowerShell."""
    # Try pwsh (PowerShell 7) first
    pwsh = shutil.which("pwsh")
    if pwsh:
        return pwsh
    # Try common install locations
    for path in [
        r"C:\Program Files\PowerShell\7\pwsh.exe",
        r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
    ]:
        if os.path.exists(path):
            return path
    return None


def start_ovms_server(ovms_args, rest_port):
    """Start the OVMS server using PowerShell to handle Windows DLL loading."""
    pwsh = find_pwsh()
    if not pwsh:
        print("Error: PowerShell not found. Required to start OVMS on Windows.")
        sys.exit(1)

    ovms_dir_escaped = OVMS_DIR.replace("'", "''")
    args_str = ",".join(f"'{a}'" for a in ovms_args)

    ps_script = f"""
Set-Location '{ovms_dir_escaped}'
$env:PATH = (Get-Location).Path + ';' + (Get-Location).Path + '\\python;' + $env:PATH
$env:PYTHONHOME = (Get-Location).Path + '\\python'
$proc = Start-Process -FilePath '.\\ovms.exe' -ArgumentList {args_str} -NoNewWindow -PassThru
Write-Output $proc.Id
"""
    result = subprocess.run(
        [pwsh, "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=30,
    )

    # Parse the PID from output (last non-empty line that's a number)
    pid = None
    for line in result.stdout.strip().split("\n"):
        line = line.strip()
        if line.isdigit():
            pid = int(line)

    if result.returncode != 0 or pid is None:
        print(f"Error starting OVMS:")
        if result.stderr:
            print(result.stderr)
        if result.stdout:
            print(result.stdout)
        sys.exit(1)

    return pid


def cmd_run(args):
    """Start OVMS server with specified model."""
    if not os.path.exists(OVMS_BIN):
        print(f"Error: OVMS binary not found at {OVMS_BIN}")
        print("Run the installer first or set OVMS_DIR environment variable.")
        sys.exit(1)

    if check_health(args.rest_port):
        print(f"OVMS is already running on port {args.rest_port}.")
        models = get_models(args.rest_port)
        if models:
            print(f"Models loaded: {', '.join(models.keys())}")
        return

    model_path = os.path.normpath(os.path.abspath(args.model_path))

    if not os.path.exists(model_path):
        print(f"Error: Model path does not exist: {model_path}")
        sys.exit(1)

    ovms_args = [
        "--port", str(args.grpc_port),
        "--rest_port", str(args.rest_port),
        "--model_name", args.model,
        "--model_path", model_path,
    ]

    if args.device:
        ovms_args.extend(["--target_device", args.device])

    print(f"Starting OVMS with model '{args.model}'...")
    print(f"  Model path: {model_path}")
    print(f"  Device:     {args.device or 'CPU (default)'}")
    print(f"  REST port:  {args.rest_port}")
    print()

    pid = start_ovms_server(ovms_args, args.rest_port)
    print(f"  OVMS process started (PID: {pid})")

    if not wait_for_ready(args.rest_port):
        print("Error: OVMS failed to become ready within 60 seconds.")
        sys.exit(1)

    models = get_models(args.rest_port)
    if models:
        print(f"\nModels loaded:")
        for name, info in models.items():
            for v in info.get("model_version_status", []):
                state = v.get("state", "unknown")
                version = v.get("version", "?")
                print(f"  {name} (v{version}): {state}")

    print(f"\nOVMS is running (PID: {pid}). To stop: taskkill /F /PID {pid}")
    print(f"\nAPI endpoints:")
    print(f"  Health:  http://localhost:{args.rest_port}/v2/health/ready")
    print(f"  Config:  http://localhost:{args.rest_port}/v1/config")
    print(f"  Predict: http://localhost:{args.rest_port}/v2/models/{args.model}/infer")


def cmd_health(args):
    """Check if OVMS is running."""
    if check_health(args.rest_port):
        print(f"OVMS is healthy on port {args.rest_port}")
        models = get_models(args.rest_port)
        if models:
            print(f"Models loaded: {', '.join(models.keys())}")
    else:
        print(f"OVMS is not running on port {args.rest_port}")
        sys.exit(1)


def cmd_models(args):
    """List loaded models."""
    models = get_models(args.rest_port)
    if not models:
        print("OVMS is not running or no models loaded.")
        sys.exit(1)

    print(f"{'Model':<20} {'Version':<10} {'State':<15} {'Status':<10}")
    print("-" * 55)
    for name, info in models.items():
        for v in info.get("model_version_status", []):
            print(
                f"{name:<20} "
                f"{v.get('version', '?'):<10} "
                f"{v.get('state', '?'):<15} "
                f"{v.get('status', {}).get('error_code', '?'):<10}"
            )


def main():
    parser = argparse.ArgumentParser(
        description="OVMS CLI — Developer-friendly wrapper for OpenVINO Model Server",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s run --model resnet --model-path ./models/resnet50
  %(prog)s health
  %(prog)s models
        """,
    )
    parser.add_argument(
        "--rest-port", type=int, default=DEFAULT_REST_PORT,
        help="REST API port (default: 8000)",
    )
    parser.add_argument(
        "--grpc-port", type=int, default=DEFAULT_GRPC_PORT,
        help="gRPC port (default: 9000)",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # run
    run_parser = subparsers.add_parser("run", help="Start OVMS with a model")
    run_parser.add_argument("--model", required=True, help="Model name")
    run_parser.add_argument("--model-path", required=True, help="Path to model directory")
    run_parser.add_argument("--device", default=None, help="Target device (CPU, GPU, NPU)")
    run_parser.set_defaults(func=cmd_run)

    # health
    health_parser = subparsers.add_parser("health", help="Check OVMS health")
    health_parser.set_defaults(func=cmd_health)

    # models
    models_parser = subparsers.add_parser("models", help="List loaded models")
    models_parser.set_defaults(func=cmd_models)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
