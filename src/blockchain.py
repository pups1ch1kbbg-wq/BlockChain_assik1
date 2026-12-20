"""Blocks, headers, genesis block, and shared JSON file persistence."""

import json
import os
import time
from typing import Any

from src.hash import sha256_hex
from src.merkle import merkle_root


def compute_header_hash(header: dict[str, Any]) -> str:
    payload = (
        f"{header['index']}|"
        f"{header['timestamp']}|"
        f"{header['previous_hash']}|"
        f"{header['merkle_root']}|"
        f"{header['miner']}|"
        f"{header['nonce']}"
    )
    return sha256_hex(payload)


def create_genesis_block(miner: str, message: str = "Genesis block for Assignment 1") -> dict[str, Any]:
    records = [message]
    header = {
        "index": 0,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "previous_hash": "0" * 64,
        "merkle_root": merkle_root(records),
        "miner": miner,
        "nonce": 0,
    }
    return {
        "header": header,
        "body": records,
        "hash": compute_header_hash(header),
    }


def load_state(path: str, miner: str, genesis_message: str = "Genesis block for Assignment 1") -> dict[str, Any]:
    if not os.path.exists(path):
        state = {
            "chain": [create_genesis_block(miner, genesis_message)],
            "pending_records": [],
        }
        save_state(path, state)
        return state
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(path: str, state: dict[str, Any]) -> None:
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp_path, path)