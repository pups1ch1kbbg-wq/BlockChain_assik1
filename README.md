# BlockChain Assignment 1 & 2

Coursework repository for blockchain assignments (`assignment-1` and `assignment-2` branches, PR `#1` merged into `assignment-1`).

## Project Structure
- `src/crypto_rsa.py` — key generation and basic RSA utilities
- `src/signature.py` — message signing and signature verification
- `src/a1_bridge.py` — hashing helpers and compatibility bridge to Assignment 1
- `src/ledger.py` — accounting, UTXO tracking, and transaction construction
- `src/pos_chain.py` — chain state and PoS validation logic
- `src/cli.py` — CLI demo script
- `tests/test_pos_chain.py` — unit tests
- `.gitignore` — excludes local wallet/chain state files (`*.json`) and cache (`__pycache__/`)

## Running
```bash
python -m unittest discover -s tests -v
python -m src.cli
