"""Merkle tree construction, root calculation, and proof verification."""

from src.hash import sha256_hex


def hash_record(record: str) -> str:
    return sha256_hex(record)


def hash_pair(left_hex: str, right_hex: str) -> str:
    return sha256_hex((left_hex + right_hex).lower())


def build_levels(records: list[str]) -> list[list[str]]:
    if not records:
        return [[sha256_hex("")]]
    level = [hash_record(r) for r in records]
    levels = [level]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level = level + [level[-1]]
        next_level = []
        for i in range(0, len(level), 2):
            next_level.append(hash_pair(level[i], level[i + 1]))
        levels.append(next_level)
        level = next_level
    return levels


def merkle_root(records: list[str]) -> str:
    return build_levels(records)[-1][0]


def get_merkle_proof(records: list[str], index: int) -> list[dict]:
    if index < 0 or index >= len(records):
        raise IndexError("Record index out of range")
    levels = build_levels(records)
    proof = []
    idx = index
    for level in levels[:-1]:
        if len(level) % 2 == 1:
            level = level + [level[-1]]
        if idx % 2 == 0:
            sibling = level[idx + 1]
            position = "right"
        else:
            sibling = level[idx - 1]
            position = "left"
        proof.append({"hash": sibling, "position": position})
        idx //= 2
    return proof


def verify_merkle_proof(record: str, proof: list[dict], expected_root: str) -> bool:
    current = hash_record(record)
    for step in proof:
        sibling = step["hash"]
        pos = step["position"]
        if pos == "right":
            current = hash_pair(current, sibling)
        elif pos == "left":
            current = hash_pair(sibling, current)
        else:
            return False
    return current == expected_root