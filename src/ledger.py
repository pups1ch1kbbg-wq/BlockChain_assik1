import json
import os
import time
from src.a1_bridge import hash_obj
from src.crypto_rsa import generate_keys
from src.signature import sign_message, verify_signature

def pubkey_to_address(pub_key: tuple[int, int]) -> str:
    e, n = pub_key
    return f"{e}:{n}"

def short_addr(addr: str) -> str:
    return addr if len(addr) <= 14 else f"{addr[:6]}...{addr[-4:]}"

def tx_signing_payload(tx: dict) -> str:
    payload = {
        "type": tx["type"],
        "inputs": [{"tx_id": i["tx_id"], "index": i["index"]} for i in tx["inputs"]],
        "outputs": tx["outputs"],
        "note": tx["note"],
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))

def build_tx(tx_type: str, inputs: list[dict], outputs: list[dict], note: str = "", timestamp: float | None = None) -> dict:
    tx = {
        "type": tx_type,
        "inputs": inputs,
        "outputs": outputs,
        "note": note,
        "timestamp": time.time() if timestamp is None else timestamp,
    }
    tx["id"] = hash_obj(tx)
    return tx

class Wallet:
    def __init__(self, path: str = "wallet_private.json"):
        self.path = path
        self.accounts: dict[str, dict] = {}
        if os.path.exists(self.path):
            self.load()

    def load(self) -> None:
        with open(self.path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        for name, entry in raw.items():
            self.accounts[name] = {
                "name": name,
                "address": entry["address"],
                "public_key": tuple(entry["public_key"]),
                "private_key": tuple(entry["private_key"]),
            }

    def save(self) -> None:
        serializable = {
            name: {
                "address": acc["address"],
                "public_key": list(acc["public_key"]),
                "private_key": list(acc["private_key"]),
            }
            for name, acc in self.accounts.items()
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(serializable, f, indent=2)

    def create_account(self, name: str, bits: int = 512) -> dict:
        if name in self.accounts:
            raise ValueError(f"Account '{name}' already exists")
        pub, priv = generate_keys(bits=bits)
        acc = {"name": name, "address": pubkey_to_address(pub), "public_key": pub, "private_key": priv}
        self.accounts[name] = acc
        self.save()
        return acc

    def get_by_address(self, address: str) -> dict | None:
        for acc in self.accounts.values():
            if acc["address"] == address:
                return acc
        return None

def compute_utxo_from_blocks(blocks: list[dict]) -> dict[tuple[str, int], dict]:
    utxo: dict[tuple[str, int], dict] = {}
    for block in blocks:
        for tx in block["transactions"]:
            for inp in tx["inputs"]:
                utxo.pop((inp["tx_id"], inp["index"]), None)
            for idx, out in enumerate(tx["outputs"]):
                utxo[(tx["id"], idx)] = {
                    "address": out["address"],
                    "amount": out["amount"],
                    "locked": bool(out.get("locked", False)),
                }
    return utxo

def balances_for_address(utxo: dict[tuple[str, int], dict], address: str) -> tuple[int, int]:
    available = sum(o["amount"] for o in utxo.values() if o["address"] == address and not o["locked"])
    locked = sum(o["amount"] for o in utxo.values() if o["address"] == address and o["locked"])
    return available, locked

def validate_transaction(
    tx: dict,
    utxo: dict[tuple[str, int], dict],
    pending_txs: list[dict],
    sender_address: str | None = None,
    sender_pub_key: tuple[int, int] | None = None,
) -> tuple[bool, str]:
    tx_type = tx["type"]
    outputs = tx["outputs"]

    for out in outputs:
        amt = out["amount"]
        if isinstance(amt, bool) or not isinstance(amt, int) or amt <= 0:
            return False, "amount must be a positive integer"

    if tx_type in ("genesis", "faucet", "reward"):
        if tx_type == "faucet" and (len(outputs) != 1 or outputs[0]["amount"] != 100):
            return False, "faucet must have one output of 100"
        if tx_type == "reward" and (len(outputs) != 1 or outputs[0]["amount"] != 10):
            return False, "reward must have one output of 10"
        if tx_type == "genesis" and (len(outputs) != 1 or outputs[0]["amount"] != 50 or not outputs[0].get("locked")):
            return False, "genesis must have one locked output of 50"
        return True, "ok"

    inputs = tx["inputs"]
    if not inputs:
        return False, "transaction has no inputs"

    seen_in_tx = set()
    for inp in inputs:
        key = (inp["tx_id"], inp["index"])
        if key in seen_in_tx:
            return False, "duplicate input within transaction"
        seen_in_tx.add(key)

    pending_refs = {(i["tx_id"], i["index"]) for p in pending_txs for i in p["inputs"]}
    payload = tx_signing_payload(tx)
    input_sum = 0

    for inp in inputs:
        key = (inp["tx_id"], inp["index"])
        if key not in utxo:
            return False, f"input {key[0][:8]}:{key[1]} does not exist or is already spent"
        if key in pending_refs:
            return False, f"input {key[0][:8]}:{key[1]} is already used in pending transactions"
        out = utxo[key]
        if sender_address and out["address"] != sender_address:
            return False, "input does not belong to sender"
        if tx_type in ("transfer", "stake") and out["locked"]:
            return False, "cannot spend locked output in transfer or stake"
        pub = sender_pub_key
        if pub is None:
            parts = out["address"].split(":")
            if len(parts) != 2:
                return False, "invalid sender address format"
            pub = (int(parts[0]), int(parts[1]))
        sig = inp.get("signature")
        if sig is None or not verify_signature(payload, sig, pub):
            return False, "invalid transaction signature"
        input_sum += out["amount"]

    output_sum = sum(o["amount"] for o in outputs)
    if input_sum != output_sum:
        return False, f"inputs sum ({input_sum}) != outputs sum ({output_sum})"

    if tx_type == "unstake":
        spent_locked = sum(
            utxo[(i["tx_id"], i["index"])]["amount"]
            for i in inputs
            if utxo[(i["tx_id"], i["index"])]["locked"]
        )
        new_locked = sum(o["amount"] for o in outputs if o.get("locked", False))
        total_locked_now = sum(o["amount"] for o in utxo.values() if o["locked"])
        if total_locked_now - spent_locked + new_locked <= 0:
            return False, "unstake would leave no locked coins in the system"

    return True, "ok"

def create_signed_spend_tx(
    tx_type: str,
    sender_acc: dict,
    utxo: dict[tuple[str, int], dict],
    pending_txs: list[dict],
    outputs: list[dict],
    note: str = "",
    require_locked_inputs: bool = False,
) -> tuple[dict | None, str]:
    addr = sender_acc["address"]
    pending_refs = {(i["tx_id"], i["index"]) for p in pending_txs for i in p["inputs"]}
    needed = sum(o["amount"] for o in outputs)
    selected = []
    total = 0
    for key, out in sorted(utxo.items()):
        if out["address"] != addr or key in pending_refs:
            continue
        if bool(out["locked"]) != require_locked_inputs:
            continue
        selected.append(key)
        total += out["amount"]
        if total >= needed:
            break
    if total < needed:
        return None, "insufficient funds for requested outputs"
    tx_inputs = [{"tx_id": k[0], "index": k[1], "signature": None} for k in selected]
    tx = build_tx(tx_type, tx_inputs, outputs, note=note)
    payload = tx_signing_payload(tx)
    for inp in tx["inputs"]:
        inp["signature"] = sign_message(payload, sender_acc["private_key"])
    ok, reason = validate_transaction(tx, utxo, pending_txs, addr, sender_acc["public_key"])
    if not ok:
        return None, reason
    return tx, "ok"