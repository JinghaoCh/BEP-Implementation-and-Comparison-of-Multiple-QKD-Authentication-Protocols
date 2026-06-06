import logging
from pprint import pformat
from sys import stdout

import socket
import secrets
import json
import base64
import time
import oqs
import os
import faulthandler
import hashlib
import hmac

from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.poly1305 import Poly1305

faulthandler.enable()

def derive_session_key(psk, alice_nonce, bob_nonce):

    salt = alice_nonce + bob_nonce

    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        info=b"ml-dsa-poly1305-session"
    )

    return hkdf.derive(psk)

def create_mac(key, data):

    if mac_mode == "POLY":

        return Poly1305.generate_tag(
            key,
            data
        )

    elif mac_mode == "HMAC":

        return hmac.new(
            key,
            data,
            hashlib.sha256
        ).digest()

def verify_mac(key, data, received_mac):

    expected = create_mac(key, data)

    return secrets.compare_digest(
        expected,
        received_mac
    )

def get_mac_length():

    if mac_mode == "POLY":
        return 16

    elif mac_mode == "HMAC":
        return 32

HOST = "127.0.0.1"
PORT = 65432

sigalg = "ML-DSA-65"
mode = "PQC" # PSK or PQC
mac_mode = "POLY" # POLY or HMAC

with open("shared_key.bin", "rb") as f:
    shared_key = f.read()
# print(f"[SYSTEM] Authentication mode: {mode}")
# print(f"[SYSTEM] MAC mode: {mac_mode}")

# -------------------------
# CONNECT TO BOB
# -------------------------

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((HOST, PORT))

# -------------------------
# WARMUP
# -------------------------

for _ in range(5):
    client.sendall(b"warmup")
    client.recv(1024)

# print("[ALICE] Warmup complete")


# -------------------------
# READY SYNCHRONIZATION
# -------------------------

client.sendall(b"READY")
conn_response = client.recv(1024)

# print("[ALICE] Synchronization complete")

start_total = time.perf_counter_ns()

if mode == "PQC":
    with oqs.Signature(sigalg) as alice_signer:
        signing_time_start = time.perf_counter_ns()
        # -------------------------
        # ALICE GENERATES KEYPAIR
        # -------------------------
        
        alice_public_key = alice_signer.generate_keypair()

        # -------------------------
        # SEND ALICE HELLO AND WAIT FOR BOB HELLO
        # -------------------------

        alice_nonce = os.urandom(16)
        # print("[ALICE] nonce generated:", alice_nonce.hex())
        alice_hello = {
            "nonce": 
                base64.b64encode(alice_nonce).decode(),

            "public_key":
                base64.b64encode(alice_public_key).decode()
        }

        client.sendall(json.dumps(alice_hello).encode())

        # print("[ALICE] alice_hello sent")

        data = client.recv(65536)

        packet = json.loads(data.decode())

        bob_nonce = base64.b64decode(packet["nonce"])

        bob_public_key = base64.b64decode(packet["public_key"])

        # print("[ALICE] bob_hello received. Simulating certificate authority check...")
        # print("[ALICE] bob_nonce:", bob_nonce.hex())
        # -------------------------
        # ALICE SENDS SIGNATURE
        # -------------------------

        alice_message = b"Hello Bob, this is Alice"

        alice_combined = bob_nonce + alice_message

        start = time.perf_counter_ns()

        alice_signature = alice_signer.sign(alice_combined)

        end = time.perf_counter_ns()

        # print(f"[ALICE] Signing took {(end-start)/1_000_000:.3f} ms")

        packet = {
            "message": alice_message.decode(),

            "signature":
                base64.b64encode(alice_signature).decode()
        }

        client.sendall(json.dumps(packet).encode())

        # print("[ALICE] Signature sent")

        # -------------------------
        # RECEIVE BOB SIGNATURE
        # -------------------------

        data = client.recv(65536)

        response = json.loads(data.decode())

        bob_message = response["message"].encode()

        bob_signature = base64.b64decode(response["signature"])

        bob_combined = alice_nonce + bob_message

        # -------------------------
        # VERIFY BOB
        # -------------------------

        with oqs.Signature(sigalg) as verifier:

            start = time.perf_counter_ns()

            is_valid = verifier.verify(
                bob_combined,
                bob_signature,
                bob_public_key
            )

            end = time.perf_counter_ns()

            # print(f"[ALICE] Bob verification took {(end-start)/1_000_000:.3f} ms")

            # print("[ALICE] Bob valid?", is_valid)
            signing_time_end = time.perf_counter_ns()

    # -------------------------
    # DERIVE SESSION KEY FROM SHARED KEY (OBTAINED FROM IMAGINARY QKD PROTOCOL)
    # -------------------------
    # print("[ALICE] Simulating imaginary QKD protocol...")
    session_key = derive_session_key(
        shared_key,
        alice_nonce,
        bob_nonce
    )
    # print("[ALICE] Session key derived:", session_key.hex())

if mode == "PSK":
    signing_time_start = time.perf_counter_ns()
    signing_time_end = time.perf_counter_ns()
    pass

# -------------------------
# SEND AUTHENTICATED MESSAGE TO BOB
# -------------------------

# print("----------------------")
# print("[ALICE] Creating MAC...")
message = b"Authenticated message from Alice to Bob"
mac_time_start = time.perf_counter_ns()
nonce = secrets.token_bytes(16)
auth_data = nonce + message
if mode == "PSK":
    mac = create_mac(shared_key, auth_data)
if mode == "PQC":
    mac = create_mac(session_key, auth_data)
packet = nonce + message + mac
# print("Nonce:", nonce.hex())
# print("Message:", message.decode())
# print("[ALICE] Sending packet with MAC...")
client.sendall(packet)

# -------------------------
# RECEIVE BOB ACK
# -------------------------

# print("[ALICE] Waiting for ACK from Bob...")
response = client.recv(65536)

# print("[ALICE] ACK received. Verifying MAC...")
reply_nonce = response[:16]

mac_len = get_mac_length()
reply_message = response[16:-mac_len]
reply_mac = response[-mac_len:]
reply_data = reply_nonce + reply_message
if mode == "PSK":
    valid = verify_mac(shared_key,reply_data,reply_mac)
if mode == "PQC":
    valid = verify_mac(session_key,reply_data,reply_mac)

# print("Nonce:", reply_nonce.hex())
# print("Reply:", reply_message.decode())
# print("MAC valid:", valid)

mac_time_end = time.perf_counter_ns()
end_total = time.perf_counter_ns()

signing_ms = (signing_time_end - signing_time_start) / 1_000_000
mac_ms = (mac_time_end - mac_time_start) / 1_000_000
total_ms = (end_total - start_total) / 1_000_000

print(f"[ALICE] Total signing time: {signing_ms:.5f} ms")
print(f"[ALICE] Total MAC time: {mac_ms:.3f} ms")
print(f"[ALICE] Total time: {total_ms:.3f} ms")

# Append results to log file
with open("time_logs_1.txt", "a") as f:
    f.write(f"{mode},{mac_mode},{signing_ms},{mac_ms},{total_ms}\n")
client.close()