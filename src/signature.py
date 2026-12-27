from src.a1_bridge import hash_text
from src.crypto_rsa import mod_exp

def message_digest_int(message: str, modulus: int) -> int:
    return int(hash_text(message), 16) % modulus

def sign_message(message: str, priv_key: tuple[int, int]) -> int:
    d, n = priv_key
    return mod_exp(message_digest_int(message, n), d, n)

def verify_signature(message: str, signature: int, pub_key: tuple[int, int]) -> bool:
    e, n = pub_key
    return mod_exp(signature, e, n) == message_digest_int(message, n)