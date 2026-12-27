import copy
import json
from src.ledger import (
    Wallet,
    balances_for_address,
    compute_utxo_from_blocks,
    create_signed_spend_tx,
    short_addr,
)
from src.pos_chain import Blockchain, choose_validator, stakes_by_validator, verify_chain

VIEW_FOOTER = "View: own work"

def find_tx(chain: Blockchain, tx_id: str) -> dict | None:
    for block in chain.blocks:
        for tx in block["transactions"]:
            if tx["id"] == tx_id:
                return {"status": "confirmed", "block": block["number"], "tx": tx}
    for tx in chain.pending_txs:
        if tx["id"] == tx_id:
            return {"status": "waiting", "block": None, "tx": tx}
    return None

def show_block(chain: Blockchain, number: int) -> None:
    if not (0 <= number < len(chain.blocks)):
        print("Block not found")
        print(VIEW_FOOTER)
        return
    b = chain.blocks[number]
    val_name = chain.names.get(b["validator"], short_addr(b["validator"]))
    print(f"Block #{b['number']} | time={b['timestamp']} | validator={val_name}")
    print(f"hash={b['hash']} | prev={b['prev_hash']} | merkle={b['merkle_root']}")
    print(f"txs={len(b['transactions'])}")
    print(VIEW_FOOTER)

def show_accounts(chain: Blockchain) -> None:
    utxo = compute_utxo_from_blocks(chain.blocks)
    for addr, name in chain.names.items():
        avail, locked = balances_for_address(utxo, addr)
        print(f"Account: {name} ({short_addr(addr)}) | Available: {avail} | Locked: {locked}")
    print(VIEW_FOOTER)

def run_attack_demos(chain: Blockchain) -> None:
    base_blocks = copy.deepcopy(chain.blocks)

    atk1 = copy.deepcopy(base_blocks)
    for b in atk1[1:]:
        for tx in b["transactions"]:
            if tx["type"] == "transfer" and tx["outputs"]:
                tx["outputs"][0]["amount"] += 1
                break
    print("Attack 1 (changed amount):", verify_chain(atk1))

    atk2 = copy.deepcopy(base_blocks)
    spent_tx = None
    for b in atk2[1:]:
        for tx in b["transactions"]:
            if tx["type"] == "transfer":
                spent_tx = copy.deepcopy(tx)
                break
        if spent_tx:
            break
    if spent_tx and len(atk2) > 1:
        atk2[-1]["transactions"].insert(0, spent_tx)
    print("Attack 2 (double spend):", verify_chain(atk2))

    atk3 = copy.deepcopy(base_blocks)
    if len(atk3) > 1:
        atk3[-1]["signature"] = (atk3[-1]["signature"] or 1) + 1
    print("Attack 3 (forged signature):", verify_chain(atk3))

    atk4 = copy.deepcopy(base_blocks)
    if len(atk4) > 1:
        other = next((a for a in chain.names if a != atk4[-1]["validator"]), atk4[-1]["validator"])
        atk4[-1]["validator"] = other
    print("Attack 4 (wrong validator):", verify_chain(atk4))

def main() -> None:
    chain_path = "demo_chain.json"
    w_victor = Wallet("demo_victor_wallet.json")
    w_other = Wallet("demo_other_wallet.json")

    victor = w_victor.accounts.get("Victor") or w_victor.create_account("Victor", bits=512)
    chain1 = Blockchain(chain_path)
    chain1.init_genesis(victor["address"], "Victor")
    chain2 = Blockchain(chain_path)

    alice = w_other.create_account("Alice", bits=512)
    bob = w_other.create_account("Bob", bits=512)
    chain1.register_account_with_faucet(alice["address"], "Alice")
    chain1.register_account_with_faucet(bob["address"], "Bob")
    print(chain1.create_block(w_victor))

    utxo = compute_utxo_from_blocks(chain1.blocks)
    tx_send, reason = create_signed_spend_tx(
        "transfer", alice, utxo, chain1.pending_txs,
        [{"address": bob["address"], "amount": 30, "locked": False}], "lunch",
    )
    print("Alice->Bob 30:", chain1.submit_tx(tx_send, w_other) if tx_send else reason)
    print(chain1.create_block(w_victor))

    utxo = compute_utxo_from_blocks(chain1.blocks)
    tx_bad, reason = create_signed_spend_tx(
        "transfer", alice, utxo, chain1.pending_txs,
        [{"address": bob["address"], "amount": 500, "locked": False}], "too much",
    )
    print("Alice->Bob 500 rejected:", tx_bad is None, reason)

    utxo = compute_utxo_from_blocks(chain1.blocks)
    tx_stake, reason = create_signed_spend_tx(
        "stake", bob, utxo, chain1.pending_txs,
        [{"address": bob["address"], "amount": 50, "locked": True}], "lock 50",
    )
    print("Bob stake 50:", chain1.submit_tx(tx_stake, w_other) if tx_stake else reason)
    print(chain1.create_block(w_victor))

    utxo = compute_utxo_from_blocks(chain1.blocks)
    tx_over_lock, reason = create_signed_spend_tx(
        "transfer", bob, utxo, chain1.pending_txs,
        [{"address": alice["address"], "amount": 130, "locked": False}], "all 130",
    )
    print("Bob send 130 rejected:", tx_over_lock is None, reason)

    for _ in range(4):
        utxo = compute_utxo_from_blocks(chain1.blocks)
        stakes = stakes_by_validator(utxo)
        turn = choose_validator(chain1.blocks[-1]["hash"], len(chain1.blocks), stakes)
        signer = w_victor if w_victor.get_by_address(turn) else w_other
        print(chain1.create_block(signer))

    chain2.load()
    print("Second client verify:", verify_chain(chain2.blocks))
    run_attack_demos(chain2)
    show_accounts(chain2)
    show_block(chain2, 1)
    print("Tx lookup:", json.dumps(find_tx(chain2, chain2.blocks[0]["transactions"][0]["id"]) is not None))

if __name__ == "__main__":
    main()