from cryptography.fernet import Fernet
from app.core.config import settings
import base64
import hashlib

def get_user_key(user_id: str) -> Fernet:
    # Derive unique key per user from their ID + server secret
    raw = f"{user_id}:{settings.secret_key}".encode()
    key = base64.urlsafe_b64encode(hashlib.sha256(raw).digest())
    return Fernet(key)

def encrypt_file(data: bytes, user_id: str) -> bytes:
    return get_user_key(user_id).encrypt(data)

def decrypt_file(data: bytes, user_id: str) -> bytes:
    return get_user_key(user_id).decrypt(data)

def encrypt_text(text: str, user_id: str) -> str:
    return get_user_key(user_id).encrypt(text.encode()).decode()

def decrypt_text(text: str, user_id: str) -> str:
    return get_user_key(user_id).decrypt(text.encode()).decode()
