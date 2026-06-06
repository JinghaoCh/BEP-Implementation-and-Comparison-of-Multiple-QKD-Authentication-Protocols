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
# CREATE SERVER
# -------------------------

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen()

# print(f"[BOB] Listening on {HOST}:{PORT}")

if mode == "PQC":
    with oqs.Signature(sigalg) as bob_signer:

        # -------------------------
        # BOB GENERATES KEYPAIR
        # -------------------------

        bob_public_key = bob_signer.generate_keypair()

        # -------------------------
        # BOB WAITS FOR ALICE HELLO
        # -------------------------
        conn, addr = server.accept()
        # print(f"[BOB] Connected by {addr}")

        # -------------------------
        # WARMUP
        # -------------------------

        for _ in range(5):
            data = conn.recv(1024)

            if data == b"warmup":
                conn.sendall(b"warmup_ack")

        # print("[BOB] Warmup complete")

        # -------------------------
        # READY SYNCHRONIZATION
        # -------------------------

        data = conn.recv(1024)

        if data == b"READY":
            conn.sendall(b"READY_ACK")

        # print("[BOB] Synchronization complete")

        # -------------------------
        # RECEIVE ALICE HELLO AND SEND BOB HELLO
        # -------------------------

        data = conn.recv(65536)

        packet = json.loads(data.decode())

        alice_nonce = base64.b64decode(packet["nonce"])

        alice_public_key = base64.b64decode(packet["public_key"])

        # print("[BOB] alice_hello received.")

        bob_nonce = os.urandom(16)
        # print("[BOB] nonce generated:", bob_nonce.hex())
        bob_hello = {
            "nonce": 
                base64.b64encode(bob_nonce).decode(),

            "public_key":
                base64.b64encode(bob_public_key).decode()
        }

        conn.sendall(json.dumps(bob_hello).encode())

        # print("[BOB] bob_hello sent. Simulating certificate authority check...")
        # print("[BOB] alice_nonce:", alice_nonce.hex())
        # -------------------------
        # BOB SENDS SIGNATURE
        # -------------------------

        bob_message = b"Hello Alice, this is Bob"
        bob_combined = alice_nonce + bob_message
        
        bob_signature = bob_signer.sign(bob_combined)

        response_packet = {

            "message": bob_message.decode(),

            "signature":
                base64.b64encode(bob_signature).decode(),
        }

        conn.sendall(json.dumps(response_packet).encode())

        # print("[BOB] Signature sent")

        # -------------------------
        # RECEIVE ALICE SIGNATURE
        # -------------------------

        data = conn.recv(65536)

        response = json.loads(data.decode())

        alice_message = response["message"].encode()

        alice_signature = base64.b64decode(response["signature"])

        alice_combined = bob_nonce + alice_message

        # -------------------------
        # VERIFY ALICE
        # -------------------------

        with oqs.Signature(sigalg) as verifier:

            is_valid = verifier.verify(
                alice_combined,
                alice_signature,
                alice_public_key
            )

            # print("[BOB] Alice valid?", is_valid)
        
    # -------------------------
    # DERIVE SESSION KEY FROM SHARED KEY (OBTAINED FROM IMAGINARY QKD PROTOCOL)
    # -------------------------

    session_key = derive_session_key(
        shared_key,
        alice_nonce,
        bob_nonce
    )

if mode == "PSK":
    conn, addr = server.accept()
    # print(f"[BOB] Connected by {addr}")

    # -------------------------
    # WARMUP
    # -------------------------

    for _ in range(5):
        data = conn.recv(1024)

        if data == b"warmup":
            conn.sendall(b"warmup_ack")

    # print("[BOB] Warmup complete")

    # -------------------------
    # READY SYNCHRONIZATION
    # -------------------------

    data = conn.recv(1024)

    if data == b"READY":
        conn.sendall(b"READY_ACK")

    # print("[BOB] Synchronization complete")

# -------------------------
# BOB RECEIVES MESSAGE AND VERIFIES MAC
# -------------------------

# print("----------------------")
# print("[BOB] Waiting for messages from Alice...")
while True:
    data = conn.recv(65536)

    if not data:
        break

    # Structure: nonce (16) + message + mac (16)

    # print("[BOB] Message received. Verifying MAC...")
    if mode == "PSK":
        pass
    nonce = data[:16]

    mac_len = get_mac_length()
    received_mac = data[-mac_len:]
    message = data[16:-mac_len]
    check_msg = nonce + message

    if mode == "PSK":
        valid = verify_mac(shared_key,check_msg,received_mac)
    if mode == "PQC":
        valid = verify_mac(session_key,check_msg,received_mac)

    # print("Nonce:", nonce.hex())
    # print("Message:", message.decode())
    # print("MAC valid:", valid)

    # -------------------------
    # BOB ACK
    # -------------------------

    # print("[BOB] Sending ACK to Alice...")
    reply = b"ACK from Bob"
    reply_nonce = secrets.token_bytes(16)

    reply_data = reply_nonce + reply

    if mode == "PSK":
        reply_mac = create_mac(shared_key, reply_data)
    if mode == "PQC":
        reply_mac = create_mac(session_key, reply_data)

    packet = reply_nonce + reply + reply_mac
    # print("Nonce:", reply_nonce.hex())
    # print("[BOB] Sending ACK with MAC...")
    conn.sendall(packet)
conn.close()