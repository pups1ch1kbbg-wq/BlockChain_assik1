import random

def mod_exp(base: int, exp: int, mod: int) -> int:
    result = 1
    base %= mod
    while exp > 0:
        if exp & 1:
            result = (result * base) % mod
        base = (base * base) % mod
        exp >>= 1
    return result

def egcd(a: int, b: int) -> tuple[int, int, int]:
    if b == 0:
        return a, 1, 0
    g, x1, y1 = egcd(b, a % b)
    return g, y1, x1 - (a // b) * y1

def mod_inv(a: int, m: int) -> int:
    g, x, _ = egcd(a % m, m)
    if g != 1:
        raise ValueError("No modular inverse exists")
    return x % m

def is_prime_mr(n: int, rounds: int = 16) -> bool:
    if n < 2:
        return False
    small_primes = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small_primes:
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    r = 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(rounds):
        a = random.randrange(2, n - 1)
        x = mod_exp(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = mod_exp(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

def generate_prime(bits: int) -> int:
    while True:
        candidate = random.getrandbits(bits)
        candidate |= (1 << (bits - 1)) | 1
        if is_prime_mr(candidate):
            return candidate

def generate_keys(bits: int = 512) -> tuple[tuple[int, int], tuple[int, int]]:
    half = bits // 2
    e = 65537
    while True:
        p = generate_prime(half)
        q = generate_prime(half)
        if p == q:
            continue
        n = p * q
        phi = (p - 1) * (q - 1)
        if n.bit_length() >= bits:
            g, _, _ = egcd(e, phi)
            if g == 1:
                d = mod_inv(e, phi)
                return (e, n), (d, n)

def encrypt_int(msg_int: int, pub_key: tuple[int, int]) -> int:
    e, n = pub_key
    if not (0 <= msg_int < n):
        raise ValueError("Message integer out of range for modulus n")
    return mod_exp(msg_int, e, n)

def decrypt_int(ct_int: int, priv_key: tuple[int, int]) -> int:
    d, n = priv_key
    return mod_exp(ct_int, d, n)

def encrypt_text(message: str, pub_key: tuple[int, int]) -> list[int]:
    e, n = pub_key
    chunk_size = max(1, (n.bit_length() - 1) // 8)
    raw = message.encode("utf-8")
    return [mod_exp(int.from_bytes(raw[i:i + chunk_size], "big"), e, n) for i in range(0, len(raw), chunk_size)]

def decrypt_text(blocks: list[int], priv_key: tuple[int, int]) -> str:
    d, n = priv_key
    out = bytearray()
    for c in blocks:
        m = mod_exp(c, d, n)
        length = max(1, (m.bit_length() + 7) // 8) if m > 0 else 0
        out.extend(m.to_bytes(length, "big"))
    return out.decode("utf-8", errors="replace")