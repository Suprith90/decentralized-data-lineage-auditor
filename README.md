# Decentralized Data Integrity & Lineage Auditor

A decentralized framework designed to monitor distributed data pipelines in real-time, detect data tampering (Man-in-the-Middle attacks), and audit cryptographic lineage using Ethereum smart contracts and Merkle Tree structures.

---

## 🏗️ Project Architecture

The application is structured into three main components:

1. **Blockchain Layer (`/blockchain`)**:
   - A local **Hardhat** developer network.
   - A Solidity smart contract (`DataLineageAuditor.sol`) that records (anchors) Merkle Roots and simulated IPFS CIDs of data batches, and manages whitelist access control for pipeline nodes.
   - Standardized SHA-256 Merkle proof verification implemented directly inside Solidity.

2. **Data Pipeline Engine (`/pipeline`)**:
   - A Python virtual environment.
   - **Merkle Tree Generator (`merkle_utils.py`)**: Computes deterministic leaf hashes, constructs order-independent paired SHA-256 trees, and generates validation paths (proofs) for any leaf record.
   - **Data Streamer (`pipeline_streamer.py`)**: Simulates a live IoT telemetry stream (device_id, sequence_number, timestamp, temperature), packages records into batches of 50, and automatically anchors batch roots on-chain.
   - **FastAPI API Server (`main.py`)**: Runs the streamer in the background, serves batches and mock storage payloads, and coordinates the Man-in-the-Middle (MitM) exploit simulation.

3. **Frontend Dashboard (`/dashboard`)**:
   - A modern React dashboard built with **Vite** and styled with a custom dark-mode, glassmorphism UI.
   - Integrates with `ethers.js` to read anchored roots directly from the local blockchain.
   - Performs real-time cryptographic audit checks by loading mock storage logs, re-computing Merkle Roots, and verifying proofs against on-chain anchors.
   - Features a live status card ("SECURE" vs "TAMPERED") and highlights the exact record tampered with down to the index.

---

## 📂 Directory Structure

```
/project-2
├── blockchain/
│   ├── contracts/
│   │   └── DataLineageAuditor.sol   # Solidity Contract
│   ├── scripts/
│   │   └── deploy.js                # Deployment script (writes shared_config.json)
│   ├── hardhat.config.js            # Hardhat configuration (Chain ID 1337)
│   └── package.json                 # Blockchain environment dependencies
├── pipeline/
│   ├── mock_storage/                # Local mock IPFS storage folder
│   ├── venv/                        # Python virtual environment
│   ├── main.py                      # FastAPI App
│   ├── merkle_utils.py              # Cryptographic Merkle utilities
│   ├── pipeline_streamer.py         # IoT stream & blockchain anchoring loop
│   └── requirements.txt             # Python libraries
├── dashboard/
│   ├── src/
│   │   ├── App.jsx                  # Main React component (Ethers & audit logic)
│   │   ├── index.css                # Premium custom styling system
│   │   └── main.jsx                 # Entrypoint
│   ├── index.html                   # HTML template
│   ├── package.json                 # Dashboard dependencies
│   └── vite.config.js               # Vite configurations
├── shared_config.json               # Auto-generated contract deployment bridge
├── start.py                         # Unified Python orchestrator script
└── README.md                        # Walkthrough & Presentation Guide (This file)
```

---

## 🚀 Presentation Demo Guide

Follow these steps to deploy and run the entire lineage auditor demonstration:

### 📋 Prerequisites
- **Node.js** (v18+ recommended)
- **Python** (v3.12+ recommended)

---

### 1. Launching the Services
The project includes a unified orchestrator script that boots the local blockchain, deploys the smart contract, and launches the FastAPI pipeline and React dev servers.

Open a terminal at the root of the project and run:
```powershell
python start.py
```

*What the startup script is doing behind the scenes:*
1. **Boots the Hardhat Local Node** on `http://127.0.0.1:8545`.
2. **Deploys `DataLineageAuditor.sol`** and saves the contract address and ABI to `shared_config.json`.
3. **Starts the FastAPI server** (`http://127.0.0.1:8000`) and launches the background Python streamer.
4. **Starts the Vite dev server** for the dashboard (`http://localhost:5173`).

---

### 2. Accessing the Dashboard
Open your browser and navigate to:
```
http://localhost:5173
```
- You will see a dark, glowing dashboard.
- The pipeline status card should show **SECURE / UNTAMPERED** (with a pulsing green glow).
- The sidebar will show new batches appearing every 5 seconds.
- Select a batch to view the 50 telemetry log records.
- Click on any record row in the table to load its **Cryptographic Lineage Audit** (computed leaf hash, sibling path proofs, and on-chain Solidity verification result).

---

### 3. Simulating a Man-in-the-Middle Attack
To demonstrate the power of decentralized auditing:
1. Click the **"Trigger Mid-Pipeline MitM Attack"** button on the dashboard.
2. The button will change to **"⚡ MITM Attack Queued"**.
3. Inside the Python engine, when the next batch is built:
   - The original, correct Merkle Root is calculated and **anchored on the blockchain**.
   - A hacker alters a single record value (e.g. changing a temperature from `24.5°C` to `999.9°C`) inside the batch.
   - The tampered batch is written to the `/pipeline/mock_storage` simulated IPFS folders.
4. When the dashboard receives this new batch:
   - It re-computes the Merkle Root of the storage file.
   - It compares it against the anchored root on the blockchain.
   - Since they do not match, the pipeline health card immediately flips to a flashing red **"CRITICAL: DATA TAMPERING DETECTED"** alert!
   - In the record table, scroll down to see the exact record that was altered, highlighted with a red background and labeled **"Tampered"**.
   - Click on the tampered row to inspect it. The on-chain smart contract audit query will return `INVALID` (confirming the contract's standard `verifyProof` execution returned `false`).

---

## 🛠️ Verification & Test Verification

### Smart Contract Verification
The smart contract has been compiled with zero syntax or compilation errors:
```bash
npx hardhat compile
# Output: Compiled 1 Solidity file successfully (evm target: paris).
```

### Merkle Utility Verification
You can verify the Merkle Tree generator locally by importing the module and running:
```python
from pipeline.merkle_utils import MerkleTree
# Create mock data
data = [{"value": 1}, {"value": 2}, {"value": 3}]
tree = MerkleTree(data)
root = tree.get_root_hex()
proof = tree.generate_proof(0)
leaf = tree.get_leaf_hex(0)
assert MerkleTree.verify_proof(proof, root, leaf) == True
print("Local Merkle Proofs verified!")
```
