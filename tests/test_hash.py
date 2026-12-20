"""Unit tests for SHA-256, Merkle tree, mining, and verification."""

import hashlib
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.blockchain import create_genesis_block
from src.hash import avalanche_diff_bits, sha256_hex
from src.merkle import get_merkle_proof, merkle_root, verify_merkle_proof
from src.mining import mine_next_block
from src.verification import verify_chain


def test_sha256_vectors():
    assert sha256_hex("") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    assert sha256_hex("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    for sample in ["hello world", "a" * 55, "a" * 56, "a" * 64, "a" * 120]:
        assert sha256_hex(sample) == hashlib.sha256(sample.encode()).hexdigest()

    diff = avalanche_diff_bits(sha256_hex("abc"), sha256_hex("abd"))
    assert 0 < diff <= 256
    print(f"SHA-256 tests passed (avalanche diff abc vs abd: {diff}/256 bits)")


def test_merkle_vectors():
    assert merkle_root(["a", "b"]) == "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da"
    assert merkle_root(["a", "b", "c"]) == "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38"

    records = ["Alice -> Bob: 30", "Bob -> Carol: 15", "Carol -> Alice: 5", "Dave -> Eve: 10"]
    root = merkle_root(records)
    for i, rec in enumerate(records):
        proof = get_merkle_proof(records, i)
        assert verify_merkle_proof(rec, proof, root)
    assert not verify_merkle_proof("Tampered tx", get_merkle_proof(records, 0), root)
    print("Merkle tree & proof tests passed")


def test_mining_and_verification():
    state = {
        "chain": [create_genesis_block("Miner1", "Genesis")],
        "pending_records": ["Alice -> Bob: 30", "Bob -> Carol: 20"],
    }
    block, _ = mine_next_block(state, "Miner1")
    assert block["hash"].startswith("00")
    ok, msg = verify_chain(state)
    assert ok, msg

    state["chain"][1]["body"][1] = "Bob -> Carol: 999"
    ok_tampered, msg_tampered = verify_chain(state)
    assert not ok_tampered
    assert "Block 1" in msg_tampered
    print(f"Mining & verification tests passed (tamper detected: {msg_tampered})")


if __name__ == "__main__":
    test_sha256_vectors()
    test_merkle_vectors()
    test_mining_and_verification()