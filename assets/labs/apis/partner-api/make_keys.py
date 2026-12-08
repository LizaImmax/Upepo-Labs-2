"""Creates one API key per client. Prints each key ONCE and stores only its SHA-256 hash.
Usage: python make_keys.py chakula-mobile duka-connect"""
import hashlib, json, secrets, sys

keys = {}
for client in sys.argv[1:]:
    key = "ck_" + secrets.token_urlsafe(24)
    keys[hashlib.sha256(key.encode()).hexdigest()] = client
    print(f"{client:<16} {key}")
json.dump(keys, open("keys.json", "w"), indent=1)
print(f"\nSaved {len(keys)} key hashes to keys.json. Copy the keys now: they are not stored anywhere.")
