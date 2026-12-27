import copy
import unittest
from src.crypto_rsa import generate_keys, encrypt_text, decrypt_text
from src.signature import sign_message, verify_signature
from src.ledger import Wallet, compute_utxo_from_blocks, create_signed_spend_tx
from src.pos_chain import Blockchain, verify_chain

class TestAssignment2(unittest.TestCase):
    def test_rsa_and_signature(self):
        pub, priv = generate_keys(bits=512)
        msg = "Blockchain Assignment 2"
        ct = encrypt_text(msg, pub)
        self.assertEqual(decrypt_text(ct, priv), msg)
        sig = sign_message(msg, priv)
        self.assertTrue(verify_signature(msg, sig, pub))
        self.assertFalse(verify_signature("tampered", sig, pub))
        pub2, _ = generate_keys(bits=512)
        self.assertFalse(verify_signature(msg, sig, pub2))

    def test_demo_and_attacks(self):
        w_v = Wallet("test_victor_wallet.json")
        w_o = Wallet("test_other_wallet.json")
        victor = w_v.create_account("Victor", bits=512)
        chain = Blockchain("test_chain.json")
        chain.init_genesis(victor["address"], "Victor")

        alice = w_o.create_account("Alice", bits=512)
        bob = w_o.create_account("Bob", bits=512)
        chain.register_account_with_faucet(alice["address"], "Alice")
        chain.register_account_with_faucet(bob["address"], "Bob")
        ok, _ = chain.create_block(w_v)
        self.assertTrue(ok)

        utxo = compute_utxo_from_blocks(chain.blocks)
        tx, _ = create_signed_spend_tx("transfer", alice, utxo, chain.pending_txs, [{"address": bob["address"], "amount": 30, "locked": False}], "lunch")
        ok, _ = chain.submit_tx(tx, w_o)
        self.assertTrue(ok)
        ok, _ = chain.create_block(w_v)
        self.assertTrue(ok)

        self.assertEqual(verify_chain(chain.blocks), (True, "OK"))

        atk1 = copy.deepcopy(chain.blocks)
        for b in atk1[1:]:
            for t in b["transactions"]:
                if t["type"] == "transfer":
                    t["outputs"][0]["amount"] += 1
        self.assertFalse(verify_chain(atk1)[0])

        atk3 = copy.deepcopy(chain.blocks)
        atk3[-1]["signature"] = (atk3[-1]["signature"] or 1) + 1
        self.assertFalse(verify_chain(atk3)[0])

if __name__ == "__main__":
    unittest.main()