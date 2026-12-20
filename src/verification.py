"""Blockchain verification from the genesis block."""

from typing import Any

from src.blockchain import compute_header_hash
from src.merkle import merkle_root
from src.mining import DIFFICULTY_PREFIX


def verify_chain(state: dict[str, Any]) -> tuple[bool, str]:
    chain = state.get("chain", [])
    if not chain:
        return False, "Chain is empty"

    for i, block in enumerate(chain):
        header = block.get("header", {})
        body = block.get("body", [])
        saved_hash = block.get("hash", "")

        if header.get("index") != i:
            return False, f"Block {i}: wrong block index ({header.get('index')})"

        if i > 0:
            prev_hash = chain[i - 1]["hash"]
            if header.get("previous_hash") != prev_hash:
                return False, f"Block {i}: wrong previous block hash"

        recomputed_root = merkle_root(body)
        if header.get("merkle_root") != recomputed_root:
            return False, f"Block {i}: wrong Merkle root"

        recomputed_hash = compute_header_hash(header)
        if saved_hash != recomputed_hash:
            return False, f"Block {i}: wrong block hash"

        if i > 0 and not saved_hash.startswith(DIFFICULTY_PREFIX):
            return False, f"Block {i}: hash does not start with {DIFFICULTY_PREFIX}"

    return True, "Blockchain is valid"