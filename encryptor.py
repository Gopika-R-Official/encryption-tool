# encryptor.py
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes, padding
from cryptography.hazmat.backends import default_backend

import os
import sys
import getpass
import json
import logging
from datetime import datetime


# ─── Load config ──────────────────────────────────────────────────────────────
def load_config(config_path: str = "config.json") -> dict:
    """
    Loads settings from config.json.
    If the file doesn't exist, returns safe defaults.
    This is how real tools avoid crashing when config is missing.
    """
    defaults = {
        "default_output_extension": ".enc",
        "iterations": 200_000,
        "log_file": "encryption.log",
        "auto_delete_plaintext": False
    }
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            loaded = json.load(f)
        defaults.update(loaded)  # override defaults with anything in the file
    return defaults

CONFIG = load_config()


# ─── Logging setup ────────────────────────────────────────────────────────────
# Pipelines need logs written to a file, not just printed to screen
# logging writes timestamped entries like:
# 2024-01-15 10:23:45 - INFO - Encrypted: secret.txt -> secret.enc
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(CONFIG["log_file"]),  # write to log file
        logging.StreamHandler(sys.stdout)          # also print to screen
    ]
)
logger = logging.getLogger(__name__)


# ─── Core functions ───────────────────────────────────────────────────────────
def derive_key(password: str, salt: bytes) -> bytes:
    """Derives a 32-byte AES key from a password and salt using PBKDF2."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=CONFIG["iterations"],  # now reads from config, not hardcoded
        backend=default_backend()
    )
    return kdf.derive(password.encode())


def get_password() -> str:
    """
    Gets password from environment variable, keyfile, or interactive prompt.
    Priority order matters — environment variable wins in pipelines.
    """
    env_password = os.environ.get("ENCRYPT_PASSWORD")
    if env_password:
        logger.info("Using password from environment variable.")
        return env_password

    keyfile_path = ".keyfile"
    if os.path.exists(keyfile_path):
        with open(keyfile_path, "r") as f:
            password = f.read().strip()
        if password:
            logger.info("Using password from .keyfile.")
            return password

    password = getpass.getpass("[?] Enter encryption password: ")
    return password


def encrypt_file(input_path: str, output_path: str, password: str):
    """Encrypts a file using AES-256-CBC."""
    # Validate input file exists before doing anything
    if not os.path.exists(input_path):
        logger.error(f"Input file not found: {input_path}")
        sys.exit(1)

    salt = os.urandom(16)
    iv   = os.urandom(16)
    key  = derive_key(password, salt)

    with open(input_path, "rb") as f:
        plaintext = f.read()

    padder = padding.PKCS7(128).padder()
    padded_plaintext = padder.update(plaintext) + padder.finalize()

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded_plaintext) + encryptor.finalize()

    with open(output_path, "wb") as f:
        f.write(salt + iv + ciphertext)

    logger.info(f"Encrypted: {input_path} -> {output_path}")

    # Auto-delete plaintext if config says so
    # This is used in pipelines where you never want plaintext sitting around
    if CONFIG["auto_delete_plaintext"]:
        os.remove(input_path)
        logger.info(f"Deleted plaintext file: {input_path}")


def decrypt_file(input_path: str, output_path: str, password: str):
    """Decrypts a file using AES-256-CBC."""
    if not os.path.exists(input_path):
        logger.error(f"Input file not found: {input_path}")
        sys.exit(1)

    with open(input_path, "rb") as f:
        data = f.read()

    salt       = data[:16]
    iv         = data[16:32]
    ciphertext = data[32:]

    key = derive_key(password, salt)

    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()

    try:
        unpadder = padding.PKCS7(128).unpadder()
        plaintext = unpadder.update(padded_plaintext) + unpadder.finalize()
    except ValueError:
        logger.error("Decryption failed: wrong password or corrupted file.")
        sys.exit(1)  # exit code 1 = failure — pipeline stops here

    with open(output_path, "wb") as f:
        f.write(plaintext)

    logger.info(f"Decrypted: {input_path} -> {output_path}")


def rotate_key(input_path: str, old_password: str, new_password: str):
    """Re-encrypts a file with a new password."""
    temp_path = input_path + ".tmp"
    decrypt_file(input_path, temp_path, old_password)
    encrypt_file(temp_path, input_path, new_password)
    os.remove(temp_path)
    logger.info(f"Key rotated successfully for: {input_path}")


# ─── CLI entry point ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage:")
        print("  python encryptor.py encrypt <input> <output>")
        print("  python encryptor.py decrypt <input> <output>")
        print("  python encryptor.py rotate  <file>")
        sys.exit(1)

    command = sys.argv[1]

    if command == "encrypt":
        if len(sys.argv) != 4:
            print("[-] Usage: python encryptor.py encrypt <input> <output>")
            sys.exit(1)
        password = get_password()
        encrypt_file(sys.argv[2], sys.argv[3], password)

    elif command == "decrypt":
        if len(sys.argv) != 4:
            print("[-] Usage: python encryptor.py decrypt <input> <output>")
            sys.exit(1)
        password = get_password()
        decrypt_file(sys.argv[2], sys.argv[3], password)

    elif command == "rotate":
        if len(sys.argv) != 3:
            print("[-] Usage: python encryptor.py rotate <file>")
            sys.exit(1)
        print("[*] Key rotation — enter current password first.")
        old_password = getpass.getpass("[?] Current password: ")
        new_password = getpass.getpass("[?] New password: ")
        rotate_key(sys.argv[2], old_password, new_password)

    else:
        print(f"[-] Unknown command: {command}")
        sys.exit(1)