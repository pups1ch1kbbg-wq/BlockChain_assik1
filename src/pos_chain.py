import copy
import json
import os
import time
from src.a1_bridge import hash_obj, hash_text, merkle_root
from src.ledger import Wallet, build_tx, compute_utxo_from_blocks, validate_transaction
from src.signature import sign_message, verify_signature

def block_header_payload(block: dict) -> dict:
    return {
        "number": block["number"],
        "timestamp": block["timestamp"],
        "prev_hash": block["prev_hash"],
        "merkle_root": block["merkle_root"],
        "validator": block["validator"],
    }

def compute_block_hash(block: dict) -> str:
    return hash_obj(block_header_payload(block))

def stakes_by_validator(utxo: dict[tuple[str, int], dict]) -> dict[str, int]:
    stakes: dict[str, int] = {}
    for out in utxo.values():
        if out["locked"]:
            stakes[out["address"]] = stakes.get(out["address"], 0) + out["amount"]
    return stakes

def choose_validator(prev_hash: str, block_number: int, stakes: dict[str, int]) -> str:
    total_stake = sum(stakes.values())
    if total_stake <= 0:
        raise ValueError("No locked stake available")
    seed = int(hash_text(prev_hash + str(block_number)), 16)
    ticket = seed % total_stake
    running = 0
    for addr in sorted(stakes.keys()):
        running += stakes[addr]
        if running > ticket:
            return addr
    return sorted(stakes.keys())[-1]

class Blockchain:
    def __init__(self, path: str = "chain_pos.json", names: dict[str, str] | None = None):
        self.path = path
        self.names: dict[str, str] = names or {}
        self.blocks: list[dict] = []
        self.pending_txs: list[dict] = []
        if os.path.exists(self.path):
            self.load()

    def load(self) -> None:
        with open(self.path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.blocks = data["blocks"]
        self.pending_txs = data.get("pending_txs", [])
        self.names = data.get("names", self.names)

    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"blocks": self.blocks, "pending_txs": self.pending_txs, "names": self.names}, f, indent=2)

    def init_genesis(self, victor_address: str, victor_name: str = "Victor") -> None:
        self.names[victor_address] = victor_name
        genesis_tx = build_tx(
            "genesis",
            inputs=[],
            outputs=[{"address": victor_address, "amount": 50, "locked": True}],
            note="genesis stake",
            timestamp=0.0,
        )
        block = {
            "number": 0,
            "timestamp": 0.0,
            "prev_hash": "0" * 64,
            "merkle_root": merkle_root([genesis_tx["id"]]),
            "validator": victor_address,
            "transactions": [genesis_tx],
            "signature": None,
        }
        block["hash"] = compute_block_hash(block)
        self.blocks = [block]
        self.pending_txs = []
        self.save()

    def register_account_with_faucet(self, address: str, name: str) -> dict:
        self.names[address] = name
        tx = build_tx("faucet", inputs=[], outputs=[{"address": address, "amount": 100, "locked": False}], note=f"faucet for {name}")
        self.pending_txs.append(tx)
        self.save()
        return tx

    def submit_tx(self, tx: dict, wallet: Wallet) -> tuple[bool, str]:
        utxo = compute_utxo_from_blocks(self.blocks)
        sender_addr = None
        sender_pub = None
        if tx["inputs"]:
            first_key = (tx["inputs"][0]["tx_id"], tx["inputs"][0]["index"])
            if first_key in utxo:
                sender_addr = utxo[first_key]["address"]
                acc = wallet.get_by_address(sender_addr)
                if acc:
                    sender_pub = acc["public_key"]
        ok, reason = validate_transaction(tx, utxo, self.pending_txs, sender_addr, sender_pub)
        if not ok:
            return False, reason
        self.pending_txs.append(tx)
        self.save()
        return True, "accepted"

    def create_block(self, wallet: Wallet) -> tuple[bool, str]:
        if not self.blocks:
            return False, "chain not initialized"
        prev = self.blocks[-1]
        num = prev["number"] + 1
        utxo = compute_utxo_from_blocks(self.blocks)
        stakes = stakes_by_validator(utxo)
        chosen = choose_validator(prev["hash"], num, stakes)
        acc = wallet.get_by_address(chosen)
        if acc is None:
            return False, f"validator turn: {self.names.get(chosen, chosen[:10])} (key not in this wallet)"

        valid_txs = []
        working_utxo = copy.deepcopy(utxo)
        for tx in self.pending_txs:
            ok, _ = validate_transaction(tx, working_utxo, [])
            if ok:
                valid_txs.append(tx)
                for inp in tx["inputs"]:
                    working_utxo.pop((inp["tx_id"], inp["index"]), None)
                for idx, out in enumerate(tx["outputs"]):
                    working_utxo[(tx["id"], idx)] = {
                        "address": out["address"],
                        "amount": out["amount"],
                        "locked": bool(out.get("locked", False)),
                    }

        reward_tx = build_tx("reward", inputs=[], outputs=[{"address": chosen, "amount": 10, "locked": False}], note="block reward")
        txs = valid_txs + [reward_tx]
        block = {
            "number": num,
            "timestamp": time.time(),
            "prev_hash": prev["hash"],
            "merkle_root": merkle_root([t["id"] for t in txs]),
            "validator": chosen,
            "transactions": txs,
            "signature": None,
        }
        block["hash"] = compute_block_hash(block)
        block["signature"] = sign_message(block["hash"], acc["private_key"])
        self.blocks.append(block)
        accepted_ids = {t["id"] for t in valid_txs}
        self.pending_txs = [t for t in self.pending_txs if t["id"] not in accepted_ids]
        self.save()
        return True, f"Block {num} created by {self.names.get(chosen, chosen[:10])}"

def verify_chain(blocks: list[dict]) -> tuple[bool, str]:
    if not blocks:
        return False, "Block 0: empty chain"
    utxo: dict[tuple[str, int], dict] = {}
    faucet_accounts: set[str] = set()
    genesis_validator = blocks[0]["validator"]

    for i, block in enumerate(blocks):
        if block["number"] != i:
            return False, f"Block {i}: wrong block number"
        if i == 0:
            if block["prev_hash"] != "0" * 64:
                return False, "Block 0: invalid prev_hash"
        elif block["prev_hash"] != blocks[i - 1]["hash"]:
            return False, f"Block {i}: broken previous hash"

        if block["merkle_root"] != merkle_root([t["id"] for t in block["transactions"]]):
            return False, f"Block {i}: invalid Merkle root"
        if block["hash"] != compute_block_hash(block):
            return False, f"Block {i}: invalid block hash"

        if i > 0:
            expected_validator = choose_validator(blocks[i - 1]["hash"], i, stakes_by_validator(utxo))
            if block["validator"] != expected_validator:
                return False, f"Block {i}: wrong validator"
            parts = block["validator"].split(":")
            if len(parts) != 2:
                return False, f"Block {i}: invalid validator address"
            val_pub = (int(parts[0]), int(parts[1]))
            if not block.get("signature") or not verify_signature(block["hash"], block["signature"], val_pub):
                return False, f"Block {i}: wrong signature"

        reward_count = 0
        for tx in block["transactions"]:
            if tx["id"] != hash_obj(tx):
                return False, f"Block {i}: transaction id mismatch"
            ok, reason = validate_transaction(tx, utxo, [])
            if not ok:
                return False, f"Block {i}: {reason}"
            if tx["type"] == "faucet":
                addr = tx["outputs"][0]["address"]
                if addr == genesis_validator:
                    return False, f"Block {i}: genesis validator cannot receive faucet"
                if addr in faucet_accounts:
                    return False, f"Block {i}: duplicate faucet for account"
                faucet_accounts.add(addr)
            elif tx["type"] == "reward":
                reward_count += 1
            for inp in tx["inputs"]:
                utxo.pop((inp["tx_id"], inp["index"]), None)
            for idx, out in enumerate(tx["outputs"]):
                utxo[(tx["id"], idx)] = {
                    "address": out["address"],
                    "amount": out["amount"],
                    "locked": bool(out.get("locked", False)),
                }
        if i > 0 and reward_count != 1:
            return False, f"Block {i}: expected exactly one reward transaction"

    expected_total = 50 + 100 * len(faucet_accounts) + 10 * (len(blocks) - 1)
    actual_total = sum(o["amount"] for o in utxo.values())
    if actual_total != expected_total:
        return False, f"Block {len(blocks) - 1}: coin supply mismatch ({actual_total} != {expected_total})"
    return True, "OK"