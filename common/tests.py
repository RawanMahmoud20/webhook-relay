from django.test import TestCase
from common.security import sign_payload, verify_signature
from common.encryption import encrypt_credential, decrypt_credential


class HMACSignatureTests(TestCase):
    def test_verify_signature_with_correct_secret(self):
        body = b'{"order_id": 1}'
        secret = "test-secret"
        sig = sign_payload(body, secret)
        self.assertTrue(verify_signature(body, secret, sig))

    def test_verify_signature_with_wrong_secret_fails(self):
        body = b'{"order_id": 1}'
        sig = sign_payload(body, "correct-secret")
        self.assertFalse(verify_signature(body, "wrong-secret", sig))

    def test_verify_signature_with_tampered_payload_fails(self):
        secret = "test-secret"
        sig = sign_payload(b'{"order_id": 1}', secret)
        self.assertFalse(verify_signature(b'{"order_id": 2}', secret, sig))


class CredentialEncryptionTests(TestCase):
    def test_encrypt_decrypt_roundtrip(self):
        plaintext = "super-secret-api-key"
        encrypted = encrypt_credential(plaintext)
        self.assertNotEqual(encrypted, plaintext.encode())
        self.assertEqual(decrypt_credential(encrypted), plaintext)