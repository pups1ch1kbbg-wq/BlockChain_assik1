# Blockchain Technologies 1 — Assignment 1

Learning project only. This code is simplified and has not been audited. Never use it for real data or real money.
Machine-generated files: none.

## Structure
- `src/hash.py`: Hand-written SHA-256 implementation.
- `src/merkle.py`: Merkle tree builder, root calculator, and Merkle proofs.
- `src/blockchain.py`: Block headers, genesis block, and shared JSON file persistence.
- `src/mining.py`: Proof of Work mining (`00` prefix).
- `src/verification.py`: Full blockchain verification from genesis.
- `src/main.py`: Multi-window console client reloading the shared JSON file before every command.
- `tests/test_hash.py`: Unit tests for SHA-256, Merkle tree, mining, and tamper detection.
- `report/draft.md`: Draft report notes.

## Run
```bash
python3 tests/test_hash.py
python3 -m src.main --miner Miner1 --file chain.json