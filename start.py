import os
import sys
import time
import socket
import subprocess
import signal

processes = []

def cleanup(sig=None, frame=None):
    print("\n[Orchestrator] Shutting down all services...")
    for p in processes:
        try:
            # Terminate child process
            if os.name == 'nt':
                subprocess.call(['taskkill', '/F', '/T', '/PID', str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                p.terminate()
        except Exception as e:
            pass
    print("[Orchestrator] Cleanup complete. Exiting.")
    sys.exit(0)

# Register signals for clean exit
signal.signal(signal.SIGINT, cleanup)
signal.signal(signal.SIGTERM, cleanup)

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('127.0.0.1', port)) == 0

def wait_for_port(port, timeout=30):
    print(f"[Orchestrator] Waiting for service to start on port {port}...")
    start_time = time.time()
    while time.time() - start_time < timeout:
        if is_port_in_use(port):
            print(f"[Orchestrator] Service is online on port {port}!")
            return True
        time.sleep(0.5)
    print(f"[Orchestrator] Timeout waiting for port {port}.")
    return False

def main():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    blockchain_dir = os.path.join(root_dir, "blockchain")
    pipeline_dir = os.path.join(root_dir, "pipeline")
    dashboard_dir = os.path.join(root_dir, "dashboard")

    # Determine paths and commands based on OS
    is_windows = os.name == 'nt'
    npm_cmd = "npm.cmd" if is_windows else "npm"
    npx_cmd = "npx.cmd" if is_windows else "npx"
    python_executable = os.path.join(pipeline_dir, "venv", "Scripts", "python.exe") if is_windows else os.path.join(pipeline_dir, "venv", "bin", "python")

    print("=================================================================")
    print(" Decentralized Data Lineage Auditor - Unified Startup Script ")
    print("=================================================================")

    # 1. Start Hardhat Node
    print("\n[Step 1/4] Booting local Hardhat blockchain node...")
    node_proc = subprocess.Popen(
        [npx_cmd, "hardhat", "node"],
        cwd=blockchain_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    processes.append(node_proc)

    # Simple background printer for Hardhat logs
    def log_node():
        for line in iter(node_proc.stdout.readline, ''):
            if "Mined block" in line or "Account" in line:
                print(f"[Hardhat Node] {line.strip()}")
    
    import threading
    t = threading.Thread(target=log_node, daemon=True)
    t.start()

    # Wait for the Hardhat node to bind to port 8545
    if not wait_for_port(8545):
        print("[Error] Hardhat node failed to start. Exiting.")
        cleanup()

    # 2. Deploy Smart Contract
    print("\n[Step 2/4] Deploying DataLineageAuditor smart contract...")
    deploy_proc = subprocess.run(
        [npx_cmd, "hardhat", "run", "scripts/deploy.js", "--network", "localhost"],
        cwd=blockchain_dir,
        capture_output=True,
        text=True
    )
    
    print(deploy_proc.stdout)
    if deploy_proc.returncode != 0:
        print("[Error] Smart contract deployment failed:")
        print(deploy_proc.stderr)
        cleanup()

    # 3. Start Python Data Engine (FastAPI & Streamer)
    print("\n[Step 3/4] Starting Python Data Engine (FastAPI backend)...")
    if not os.path.exists(python_executable):
        print(f"[Error] Python virtual environment executable not found at {python_executable}.")
        cleanup()

    pipeline_proc = subprocess.Popen(
        [python_executable, "main.py"],
        cwd=pipeline_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    processes.append(pipeline_proc)

    def log_pipeline():
        for line in iter(pipeline_proc.stdout.readline, ''):
            if "INFO" in line or "WARNING" in line or "Uvicorn" in line:
                print(f"[FastAPI Engine] {line.strip()}")

    t_pipe = threading.Thread(target=log_pipeline, daemon=True)
    t_pipe.start()

    # Wait for FastAPI to start on port 8000
    if not wait_for_port(8000):
        print("[Error] FastAPI backend failed to start. Exiting.")
        cleanup()

    # 4. Start React Frontend Dashboard
    print("\n[Step 4/4] Starting React Vite Dashboard...")
    dashboard_proc = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=dashboard_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    processes.append(dashboard_proc)

    def log_dashboard():
        for line in iter(dashboard_proc.stdout.readline, ''):
            if "VITE" in line or "Local" in line:
                print(f"[React Dashboard] {line.strip()}")

    t_dash = threading.Thread(target=log_dashboard, daemon=True)
    t_dash.start()

    print("\n=================================================================")
    print(" ALL SERVICES ARE LIVE AND RUNNING!")
    print(" - Local Blockchain Node: http://127.0.0.1:8545")
    print(" - FastAPI Engine backend: http://127.0.0.1:8000")
    print(" - React Dashboard:       http://localhost:5173")
    print("=================================================================")
    print("Press Ctrl+C to terminate all services and exit.")

    # Keep running
    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()
