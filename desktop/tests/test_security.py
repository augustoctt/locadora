import unittest

from desktop.security import hash_password, verify_password


class PasswordSecurityTests(unittest.TestCase):
    def test_hash_verifies_original_password(self) -> None:
        password = "senha-de-teste-com-12"
        password_hash = hash_password(password)

        self.assertNotEqual(password, password_hash)
        self.assertTrue(verify_password(password, password_hash))

    def test_hash_does_not_verify_different_password(self) -> None:
        password_hash = hash_password("senha-de-teste-com-12")

        self.assertFalse(verify_password("outra-senha-segura-123", password_hash))

    def test_each_password_hash_uses_a_different_salt(self) -> None:
        password = "senha-de-teste-com-12"

        self.assertNotEqual(hash_password(password), hash_password(password))

    def test_rejects_short_passwords_and_malformed_hashes(self) -> None:
        with self.assertRaises(ValueError):
            hash_password("curta")
        self.assertFalse(verify_password("qualquer senha", "inválido"))


if __name__ == "__main__":
    unittest.main()
