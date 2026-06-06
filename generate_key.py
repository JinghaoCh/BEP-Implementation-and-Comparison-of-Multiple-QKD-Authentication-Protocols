import secrets

key = secrets.token_bytes(32)

with open("shared_key.bin", "wb") as f:
    f.write(key)

print("Shared key generated")