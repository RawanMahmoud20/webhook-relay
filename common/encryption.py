from cryptography.fernet import Fernet
from django.conf import settings

_fernet = Fernet(settings.ENCRYPTION_KEY.encode())


def encrypt_credential(plaintext: str) -> bytes:
    return _fernet.encrypt(plaintext.encode())


def decrypt_credential(ciphertext: bytes) -> str:
    return _fernet.decrypt(ciphertext).decode()