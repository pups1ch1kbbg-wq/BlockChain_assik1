# Assignment 1 — Blockchain Prototype

Console blockchain implementation in Python with SHA-256 hashing, Merkle trees and inclusion proofs, Proof-of-Work (PoW) mining, chain verification, and persistent JSON storage (`chain.json`).

## Author & Submission Info
- **Author:** Kairov Zhangir
- **Branch:** `assignment-1`
- **Persistence file:** `chain.json`
- **AI & Draft notes:** `PROMPTS.md`, `DRAFT.md` (if kept in the repository)

## Features
- SHA-256 hashing and block header/body integrity checks
- Merkle tree construction and inclusion proof verification (`Proof valid: True`, step count)
- Proof-of-Work mining with configurable difficulty / `nonce`
- Chain verification (`Verify`) detecting tampered records (e.g., `Block 1: wrong Merkle root`)
- Multi-window CLI execution against a shared `chain.json` file

## Project Structure
- `src/` (or root modules): hashing, Merkle tree/proofs, block/chain validation, and CLI entry point
- `chain.json`: persisted blockchain state (keep valid on final commit; revert manual tamper edits after testing)
- `PROMPTS.md`: log of AI prompts and manual verification notes (optional if no AI was used)
- `DRAFT.md`: working report notes before exporting the final PDF (optional)

## How to Run
1. Open a terminal in the project directory.
2. Start the CLI client:
   ```bash
   python main.py
