"""
utils/encryption.py
AES-256-CBC encryption for sensitive biometric and personal data.
"""

import os
import base64
import hashlib
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
import bcrypt

# Derive a 32-byte AES key from environment variable or fallback
_RAW_KEY = os.environ.get('AES_SECRET_KEY', 'smartattend-aes-key-2026-secure!')
AES_KEY = hashlib.sha256(_RAW_KEY.encode()).digest()  # Always 32 bytes


def encrypt_data(plaintext: str) -> str:
    """Encrypt a string using AES-256-CBC. Returns base64-encoded ciphertext."""
    if not plaintext:
        return ''
    iv = os.urandom(16)
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plaintext.encode('utf-8')) + padder.finalize()
    cipher = Cipher(algorithms.AES(AES_KEY), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padded) + encryptor.finalize()
    # Prepend IV so we can decrypt later
    return base64.b64encode(iv + ciphertext).decode('utf-8')


def decrypt_data(encoded: str) -> str:
    """Decrypt a base64-encoded AES-256-CBC ciphertext."""
    if not encoded:
        return ''
    try:
        raw = base64.b64decode(encoded.encode('utf-8'))
        iv = raw[:16]
        ciphertext = raw[16:]
        cipher = Cipher(algorithms.AES(AES_KEY), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded = decryptor.update(ciphertext) + decryptor.finalize()
        unpadder = padding.PKCS7(128).unpadder()
        return (unpadder.update(padded) + unpadder.finalize()).decode('utf-8')
    except Exception:
        return '[Decryption Error]'


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False
