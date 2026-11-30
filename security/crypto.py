import os, json, hmac, hashlib, base64
from typing import Any, Union
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidTag

class SaaSCryptoService:
    def __init__(self, master_key: str):
        self._master_key_bytes = master_key.encode('utf-8')
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=b"saas_proxy_nexus_salt_1337", iterations=100_000)
        self._key = kdf.derive(self._master_key_bytes)
        self._aesgcm = AESGCM(self._key)

    def hmac_digest(self, value: str) -> str:
        h = hmac.new(self._key, value.encode('utf-8'), hashlib.sha256)
        return h.hexdigest()

    def encrypt_bytes(self, data: bytes, aad: str = "") -> bytes:
        nonce = os.urandom(12)
        aad_bytes = aad.encode('utf-8') if aad else None
        ciphertext = self._aesgcm.encrypt(nonce, data, aad_bytes)
        return nonce + ciphertext

    def decrypt_bytes(self, blob: bytes, aad: str = "") -> bytes:
        if len(blob) < 12: raise ValueError("Data too short")
        nonce, ciphertext = blob[:12], blob[12:]
        aad_bytes = aad.encode('utf-8') if aad else None
        try:
            return self._aesgcm.decrypt(nonce, ciphertext, aad_bytes)
        except InvalidTag as e:
            raise ValueError("Decryption failed") from e

    def encrypt_text(self, plaintext: str, aad: str = "") -> str:
        encrypted_bytes = self.encrypt_bytes(plaintext.encode('utf-8'), aad)
        return base64.urlsafe_b64encode(encrypted_bytes).decode('ascii')

    def decrypt_text(self, token: str, aad: str = "") -> str:
        try:
            encrypted_bytes = base64.urlsafe_b64decode(token.encode('ascii'))
            decrypted_bytes = self.decrypt_bytes(encrypted_bytes, aad)
            return decrypted_bytes.decode('utf-8')
        except Exception as e:
            raise ValueError(f"Failed to decrypt text: {e}")

    def encrypt_json(self, payload: Union[dict, list], aad: str = "") -> str:
        json_str = json.dumps(payload, separators=(',', ':'))
        return self.encrypt_text(json_str, aad)

    def decrypt_json(self, token: str, aad: str = "") -> Any:
        json_str = self.decrypt_text(token, aad)
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to decode JSON after decryption: {e}")
