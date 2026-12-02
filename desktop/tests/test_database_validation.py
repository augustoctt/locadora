import unittest
from datetime import date
from decimal import Decimal

from desktop.database import DatabaseManager


class DatabaseValidationTests(unittest.TestCase):
    def test_disc_requires_complete_valid_values(self) -> None:
        DatabaseManager._validate_disc(
            "Álbum", "Artista", "Rock", date.today().year,
            "CAT-001", Decimal("5.00")
        )
        with self.assertRaises(ValueError):
            DatabaseManager._validate_disc(
                "", "Artista", "Rock", date.today().year,
                "CAT-001", Decimal("5.00")
            )
        with self.assertRaises(ValueError):
            DatabaseManager._validate_disc(
                "Álbum", "Artista", "Rock", date.today().year,
                "CAT-001", Decimal("0")
            )
        with self.assertRaises(ValueError):
            DatabaseManager._validate_disc(
                "Álbum", "Artista", "Rock", date.today().year,
                "CAT-001", Decimal("NaN")
            )

    def test_client_requires_name_and_valid_email(self) -> None:
        DatabaseManager._validate_client("Ana", "ana@example.com")
        with self.assertRaises(ValueError):
            DatabaseManager._validate_client("Ana", "e-mail-inválido")
        with self.assertRaises(ValueError):
            DatabaseManager._validate_client("", "ana@example.com")


if __name__ == "__main__":
    unittest.main()
