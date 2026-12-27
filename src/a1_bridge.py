import hashlib
import json

try:
    from src.hash import sha256_hex as _a1_hash_data
    from src.merkle import merkle_root as _a1_merkle_root
    USING_A1_LIB = True
except ImportError:
    USING_A1_LIB = False

    def _a1_hash_data(data: str) -> str:
        return hashlib.sha256(data.encode("utf-8")).hexdigest()

    def _a1_merkle_root(items: list[str]) -> str:
        if not items:
            return _a1_hash_data("")
        layer = [_a1_hash_data(x) for x in items]
        while len(layer) > 1:
            if len(layer) % 2 == 1:
                layer.append(layer[-1])
            layer = [
                _a1_hash_data((layer[i] + layer[i + 1]).lower())
                for i in range(0, len(layer), 2)
            ]
        return layer[0]

def hash_text(data: str) -> str:
    return _a1_hash_data(data)

def hash_obj(obj: dict) -> str:
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"))
    return _a1_hash_data(canonical)

def merkle_root(tx_ids: list[str]) -> str:
    return _a1_merkle_root(tx_ids)