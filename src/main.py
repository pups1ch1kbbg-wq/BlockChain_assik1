"""Console client for multi-window shared-file blockchain mining."""

import argparse

from src.blockchain import load_state, save_state
from src.merkle import get_merkle_proof, verify_merkle_proof
from src.mining import mine_next_block
from src.verification import verify_chain


def print_menu(miner: str, author: str, path: str, interface_type: str, block_count: int) -> None:
    print("=== My Blockchain ===")
    print(f"Miner: {miner}")
    print(f"author: {author}")
    print(f"file: {path}")
    print(f"interface: {interface_type}")
    print(f"blocks: {block_count}")
    print("1. Add a record")
    print("2. Show waiting records")
    print("3. Mine")
    print("4. Verify")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")


def run_cli(miner: str, path: str, author: str = "Kairov Zhangir", interface_type: str = "handmade") -> None:
    while True:
        state = load_state(path, miner)
        print_menu(miner, author, path, interface_type, len(state["chain"]))
        choice = input("> ").strip()

        if choice == "1":
            rec = input("Enter record (e.g. Alice -> Bob: 30): ").strip()
            if rec:
                state["pending_records"].append(rec)
                save_state(path, state)
                print("Record added.")
        elif choice == "2":
            pending = state.get("pending_records", [])
            if not pending:
                print("No waiting records.")
            else:
                for idx, rec in enumerate(pending):
                    print(f"  [{idx}] {rec}")
        elif choice == "3":
            block, attempts = mine_next_block(state, miner)
            save_state(path, state)
            hdr = block["header"]
            print(f"Mined block #{hdr['index']} in {attempts} attempts")
            print(f"Records: {len(block['body'])}")
            print(f"Merkle root: {hdr['merkle_root']}")
            print(f"Nonce: {hdr['nonce']}")
            print(f"Block hash: {block['hash']}")
        elif choice == "4":
            ok, msg = verify_chain(state)
            print(msg)
        elif choice == "5":
            for block in state["chain"]:
                hdr = block["header"]
                print(
                    f"Block #{hdr['index']} | miner={hdr['miner']} | nonce={hdr['nonce']} | "
                    f"root={hdr['merkle_root'][:16]}... | hash={block['hash']}"
                )
                for rec in block["body"]:
                    print(f"    - {rec}")
        elif choice == "6":
            try:
                b_idx = int(input("Block index: ").strip())
                r_idx = int(input("Record index inside block: ").strip())
                block = state["chain"][b_idx]
                records = block["body"]
                record = records[r_idx]
                proof = get_merkle_proof(records, r_idx)
                valid = verify_merkle_proof(record, proof, block["header"]["merkle_root"])
                print(f"Proof valid: {valid}")
                print(f"Proof steps: {len(proof)}")
            except (ValueError, IndexError) as exc:
                print(f"Invalid selection: {exc}")
        elif choice == "0":
            break
        else:
            print("Unknown option.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Assignment 1 Blockchain Console Client")
    parser.add_argument("--miner", required=True, help="Miner name")
    parser.add_argument("--file", default="chain.json", help="Shared blockchain JSON file")
    parser.add_argument("--author", default="Kairov Zhangir", help="Student name")
    args = parser.parse_args()
    run_cli(args.miner, args.file, args.author)


if __name__ == "__main__":
    main()