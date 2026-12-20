"""Proof of Work mining logic."""

import time
from typing import Any

from src.blockchain import compute_header_hash
from src.merkle import merkle_root

DIFFICULTY_PREFIX = "00"
REWARD_AMOUNT = 50


def mine_next_block(state: dict[str, Any], miner: str) -> tuple[dict[str, Any], int]:
    chain = state["chain"]
    prev_block = chain[-1]
    prev_hash = prev_block["hash"]
    next_index = prev_block["header"]["index"] + 1

    pending = list(state.get("pending_records", []))
    reward_tx = f"reward -> {miner}: {REWARD_AMOUNT}"
    records = [reward_tx] + pending
    root = merkle_root(records)

    header = {
        "index": next_index,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "previous_hash": prev_hash,
        "merkle_root": root,
        "miner": miner,
        "nonce": 0,
    }

    attempts = 0
    block_hash = compute_header_hash(header)
    while not block_hash.startswith(DIFFICULTY_PREFIX):
        header["nonce"] += 1
        attempts += 1
        block_hash = compute_header_hash(header)

    block = {
        "header": header,
        "body": records,
        "hash": block_hash,
    }
    chain.append(block)
    state["pending_records"] = []
    return block, attempts