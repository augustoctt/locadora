"""Acesso ao MySQL e regras transacionais da locadora."""

from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import os
from typing import Any, Iterator

import mysql.connector
from mysql.connector.cursor import MySQLCursorDict

from .security import hash_password, verify_password

ACTIVE_STATUSES = ("EM_ANDAMENTO", "ATRASADO")
RENTAL_DAYS = 5
MAX_ACTIVE_RENTALS = 3
LATE_FEE_RATE = Decimal("0.50")
LATE_DAYS_BEFORE_BLOCK = 5
BLOCK_DAYS = 30

SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id BIGINT PRIMARY KEY AUTO_INCREMENT,
        usuario VARCHAR(80) NOT NULL UNIQUE,
        senha_hash VARCHAR(255) NOT NULL,
        criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB
    """,
    """
    CREATE TABLE IF NOT EXISTS clientes (
        id BIGINT PRIMARY KEY AUTO_INCREMENT,
        nome VARCHAR(150) NOT NULL,
        email VARCHAR(190) NOT NULL UNIQUE,
        senha_hash VARCHAR(255) NULL,
        data_cadastro DATE NOT NULL,
        bloqueado_ate DATE NULL
    ) ENGINE=InnoDB
    """,
    """
    CREATE TABLE IF NOT EXISTS discos (
        id BIGINT PRIMARY KEY AUTO_INCREMENT,
        titulo VARCHAR(180) NOT NULL,
        artista VARCHAR(150) NOT NULL,
        genero VARCHAR(80) NOT NULL,
        ano_lancamento SMALLINT UNSIGNED NOT NULL,
        codigo_catalogo VARCHAR(60) NOT NULL UNIQUE,
        valor_diaria DECIMAL(10, 2) NOT NULL,
        capa_url VARCHAR(255) NULL,
        CONSTRAINT chk_disco_diaria CHECK (valor_diaria > 0)
    ) ENGINE=InnoDB
    """,
    """
    CREATE TABLE IF NOT EXISTS locacoes (
        id BIGINT PRIMARY KEY AUTO_INCREMENT,
        disco_id BIGINT NOT NULL,
        cliente_id BIGINT NOT NULL,
        data_locacao DATE NOT NULL,
        data_devolucao_prevista DATE NOT NULL,
        data_devolucao_efetiva DATE NULL,
        valor_locacao DECIMAL(10, 2) NOT NULL,
        valor_multa DECIMAL(10, 2) NOT NULL DEFAULT 0,
        status ENUM('EM_ANDAMENTO', 'ATRASADO', 'DEVOLVIDO') NOT NULL,
        CONSTRAINT fk_locacao_disco FOREIGN KEY (disco_id)
            REFERENCES discos(id) ON DELETE RESTRICT,
        CONSTRAINT fk_locacao_cliente FOREIGN KEY (cliente_id)
            REFERENCES clientes(id) ON DELETE RESTRICT,
        INDEX idx_locacao_periodo (data_locacao),
        INDEX idx_locacao_status_disco (disco_id, status),
        INDEX idx_locacao_cliente_status (cliente_id, status)
    ) ENGINE=InnoDB
    """,
)


class DatabaseManager:
    """Gerencia conexões, consultas e transações do MySQL."""

    def __init__(self) -> None:
        self.config: dict[str, Any] = {
            "host": os.getenv("DB_HOST", "127.0.0.1"),
            "port": int(os.getenv("DB_PORT", "3306")),
            "database": os.getenv("DB_NAME", "locadora_discos"),
            "user": os.getenv("DB_USER", "root"),
            "password": os.getenv("DB_PASSWORD", ""),
            "connection_timeout": 8,
        }

    @contextmanager
    def _cursor(self, write: bool = False) -> Iterator[MySQLCursorDict]:
        connection = mysql.connector.connect(**self.config)
        try:
            cursor = connection.cursor(dictionary=True)
            try:
                yield cursor
                if write:
                    connection.commit()
            except Exception:
                connection.rollback()
                raise
            finally:
                cursor.close()
        finally:
            connection.close()

    def ensure_schema(self) -> None:
        with self._cursor(write=True) as cursor:
            for statement in SCHEMA_STATEMENTS:
                cursor.execute(statement)
            for table, column, definition in (
                ("clientes", "senha_hash", "VARCHAR(255) NULL"),
                ("discos", "capa_url", "VARCHAR(255) NULL"),
            ):
                cursor.execute(
                    """
                    SELECT COUNT(*) AS existe
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s
                    """,
                    (self.config["database"], table, column),
                )
                if cursor.fetchone()["existe"] == 0:
                    cursor.execute(
                        f"ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}"
                    )

    def create_admin(self, username: str, password: str) -> None:
        username = username.strip()
        if not username:
            raise ValueError("O usuário não pode ficar vazio.")
        password_hash = hash_password(password)
        with self._cursor(write=True) as cursor:
            cursor.execute(
                "INSERT INTO usuarios (usuario, senha_hash) VALUES (%s, %s)",
                (username, password_hash),
            )

    def authenticate(self, username: str, password: str) -> bool:
        with self._cursor() as cursor:
            cursor.execute(
                "SELECT senha_hash FROM usuarios WHERE usuario = %s",
                (username.strip(),),
            )
            account = cursor.fetchone()
        return bool(account and verify_password(password, account["senha_hash"]))

    def register_customer(self, name: str, email: str, password: str) -> int:
        self._validate_client(name, email)
        password_hash = hash_password(password)
        with self._cursor(write=True) as cursor:
            cursor.execute(
                """
                INSERT INTO clientes (nome, email, senha_hash, data_cadastro)
                VALUES (%s, %s, %s, %s)
                """,
                (name.strip(), email.strip().lower(), password_hash, date.today()),
            )
            return int(cursor.lastrowid)

    def authenticate_customer(self, email: str, password: str) -> int | None:
        with self._cursor() as cursor:
            cursor.execute(
                "SELECT id, senha_hash FROM clientes WHERE email=%s",
                (email.strip().lower(),),
            )
            account = cursor.fetchone()
        if account and account["senha_hash"] and verify_password(
            password, account["senha_hash"]
        ):
            return int(account["id"])
        return None

    def list_discs(self) -> list[dict[str, Any]]:
        with self._cursor() as cursor:
            cursor.execute("SELECT * FROM discos ORDER BY titulo, artista")
            return cursor.fetchall()

    def list_available_discs(self) -> list[dict[str, Any]]:
        with self._cursor(write=True) as cursor:
            self._mark_overdue(cursor)
            cursor.execute(
                """
                SELECT d.*,
                       CASE WHEN l.id IS NULL THEN 1 ELSE 0 END AS disponivel
                FROM discos d
                LEFT JOIN locacoes l
                    ON l.disco_id=d.id AND l.status IN (%s, %s)
                ORDER BY d.titulo, d.artista
                """,
                ACTIVE_STATUSES,
            )
            return cursor.fetchall()

    def save_disc_cover(self, disc_id: int, relative_path: str) -> None:
        with self._cursor(write=True) as cursor:
            cursor.execute(
                "UPDATE discos SET capa_url=%s WHERE id=%s",
                (relative_path, disc_id),
            )
            self._require_updated(cursor, "discos", disc_id, "Disco")

    def list_customer_rentals(self, client_id: int) -> list[dict[str, Any]]:
        with self._cursor(write=True) as cursor:
            self._mark_overdue(cursor)
            cursor.execute(
                """
                SELECT l.*, d.titulo AS disco
                FROM locacoes l JOIN discos d ON d.id=l.disco_id
                WHERE l.cliente_id=%s
                ORDER BY l.data_locacao DESC, l.id DESC
                """,
                (client_id,),
            )
            return cursor.fetchall()

    def create_customer_reservation(self, disc_id: int, client_id: int) -> int:
        return self.create_rental(disc_id, client_id)

    def create_disc(
        self,
        title: str,
        artist: str,
        genre: str,
        year: int,
        catalog_code: str,
        daily_rate: Decimal,
    ) -> int:
        self._validate_disc(title, artist, genre, year, catalog_code, daily_rate)
        with self._cursor(write=True) as cursor:
            cursor.execute(
                """
                INSERT INTO discos
                    (titulo, artista, genero, ano_lancamento, codigo_catalogo, valor_diaria)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (title.strip(), artist.strip(), genre.strip(), year,
                 catalog_code.strip(), daily_rate),
            )
            return int(cursor.lastrowid)

    def update_disc(
        self,
        disc_id: int,
        title: str,
        artist: str,
        genre: str,
        year: int,
        catalog_code: str,
        daily_rate: Decimal,
    ) -> None:
        self._validate_disc(title, artist, genre, year, catalog_code, daily_rate)
        with self._cursor(write=True) as cursor:
            cursor.execute(
                """
                UPDATE discos
                SET titulo=%s, artista=%s, genero=%s, ano_lancamento=%s,
                    codigo_catalogo=%s, valor_diaria=%s
                WHERE id=%s
                """,
                (title.strip(), artist.strip(), genre.strip(), year,
                 catalog_code.strip(), daily_rate, disc_id),
            )
            self._require_updated(cursor, "discos", disc_id, "Disco")

    def delete_disc(self, disc_id: int) -> None:
        with self._cursor(write=True) as cursor:
            cursor.execute("DELETE FROM discos WHERE id=%s", (disc_id,))
            self._require_row(cursor, "Disco")

    @staticmethod
    def _validate_disc(
        title: str,
        artist: str,
        genre: str,
        year: int,
        catalog_code: str,
        daily_rate: Decimal,
    ) -> None:
        if not all(value.strip() for value in (title, artist, genre, catalog_code)):
            raise ValueError("Preencha todos os campos do disco.")
        if not 1000 <= year <= date.today().year + 1:
            raise ValueError("O ano de lançamento informado é inválido.")
        if not daily_rate.is_finite() or daily_rate <= 0:
            raise ValueError("O valor da diária deve ser maior que zero.")

    def list_clients(self) -> list[dict[str, Any]]:
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT id, nome, email, data_cadastro, bloqueado_ate
                FROM clientes ORDER BY nome
                """
            )
            return cursor.fetchall()

    def create_client(
        self, name: str, email: str, password: str | None = None
    ) -> int:
        self._validate_client(name, email)
        password_hash = hash_password(password) if password else None
        with self._cursor(write=True) as cursor:
            cursor.execute(
                """
                INSERT INTO clientes (nome, email, senha_hash, data_cadastro)
                VALUES (%s, %s, %s, %s)
                """,
                (name.strip(), email.strip().lower(), password_hash, date.today()),
            )
            return int(cursor.lastrowid)

    def update_client(
        self,
        client_id: int,
        name: str,
        email: str,
        password: str | None = None,
    ) -> None:
        self._validate_client(name, email)
        if password:
            password_hash = hash_password(password)
            statement = (
                "UPDATE clientes SET nome=%s, email=%s, senha_hash=%s WHERE id=%s"
            )
            parameters = (
                name.strip(), email.strip().lower(), password_hash, client_id
            )
        else:
            statement = "UPDATE clientes SET nome=%s, email=%s WHERE id=%s"
            parameters = (name.strip(), email.strip().lower(), client_id)
        with self._cursor(write=True) as cursor:
            cursor.execute(statement, parameters)
            self._require_updated(cursor, "clientes", client_id, "Cliente")

    def delete_client(self, client_id: int) -> None:
        with self._cursor(write=True) as cursor:
            cursor.execute("DELETE FROM clientes WHERE id=%s", (client_id,))
            self._require_row(cursor, "Cliente")

    @staticmethod
    def _validate_client(name: str, email: str) -> None:
        if not name.strip():
            raise ValueError("O nome do cliente é obrigatório.")
        if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            raise ValueError("Informe um e-mail válido.")

    def list_rentals(self) -> list[dict[str, Any]]:
        with self._cursor(write=True) as cursor:
            self._mark_overdue(cursor)
            cursor.execute(
                """
                SELECT l.*, d.titulo AS disco, c.nome AS cliente
                FROM locacoes l
                JOIN discos d ON d.id=l.disco_id
                JOIN clientes c ON c.id=l.cliente_id
                ORDER BY l.data_locacao DESC, l.id DESC
                """
            )
            return cursor.fetchall()

    def create_rental(self, disc_id: int, client_id: int) -> int:
        today = date.today()
        with self._cursor(write=True) as cursor:
            cursor.execute(
                "SELECT id, titulo, valor_diaria FROM discos WHERE id=%s FOR UPDATE",
                (disc_id,),
            )
            disc = cursor.fetchone()
            if not disc:
                raise ValueError("O disco selecionado não existe.")
            cursor.execute(
                "SELECT id, nome, bloqueado_ate FROM clientes WHERE id=%s FOR UPDATE",
                (client_id,),
            )
            client = cursor.fetchone()
            if not client:
                raise ValueError("O cliente selecionado não existe.")
            if client["bloqueado_ate"] and client["bloqueado_ate"] > today:
                raise ValueError(
                    f"Cliente bloqueado para novas locações até {client['bloqueado_ate']}."
                )
            self._mark_overdue(cursor)
            cursor.execute(
                "SELECT COUNT(*) AS total FROM locacoes "
                "WHERE disco_id=%s AND status IN (%s, %s)",
                (disc_id, *ACTIVE_STATUSES),
            )
            if cursor.fetchone()["total"]:
                raise ValueError(f"O disco '{disc['titulo']}' já está locado.")
            cursor.execute(
                "SELECT COUNT(*) AS total FROM locacoes "
                "WHERE cliente_id=%s AND status IN (%s, %s)",
                (client_id, *ACTIVE_STATUSES),
            )
            if cursor.fetchone()["total"] >= MAX_ACTIVE_RENTALS:
                raise ValueError(
                    f"O cliente já atingiu o limite de {MAX_ACTIVE_RENTALS} locações ativas."
                )

            due_date = today + timedelta(days=RENTAL_DAYS)
            rental_value = (disc["valor_diaria"] * RENTAL_DAYS).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            cursor.execute(
                """
                INSERT INTO locacoes
                    (disco_id, cliente_id, data_locacao, data_devolucao_prevista,
                     valor_locacao, valor_multa, status)
                VALUES (%s, %s, %s, %s, %s, 0, 'EM_ANDAMENTO')
                """,
                (disc_id, client_id, today, due_date, rental_value),
            )
            return int(cursor.lastrowid)

    def return_rental(self, rental_id: int) -> None:
        today = date.today()
        with self._cursor(write=True) as cursor:
            cursor.execute(
                """
                SELECT l.cliente_id, l.data_devolucao_prevista, l.status,
                       d.valor_diaria
                FROM locacoes l JOIN discos d ON d.id=l.disco_id
                WHERE l.id=%s FOR UPDATE
                """,
                (rental_id,),
            )
            rental = cursor.fetchone()
            if not rental:
                raise ValueError("A locação selecionada não existe.")
            if rental["status"] == "DEVOLVIDO":
                raise ValueError("Esta locação já foi devolvida.")

            late_days = max((today - rental["data_devolucao_prevista"]).days, 0)
            fine = (
                rental["valor_diaria"] * LATE_FEE_RATE * late_days
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            cursor.execute(
                """
                UPDATE locacoes
                SET data_devolucao_efetiva=%s, valor_multa=%s, status='DEVOLVIDO'
                WHERE id=%s
                """,
                (today, fine, rental_id),
            )
            if late_days > LATE_DAYS_BEFORE_BLOCK:
                cursor.execute(
                    "UPDATE clientes SET bloqueado_ate=%s WHERE id=%s",
                    (today + timedelta(days=BLOCK_DAYS), rental["cliente_id"]),
                )

    def delete_rental(self, rental_id: int) -> None:
        with self._cursor(write=True) as cursor:
            cursor.execute("DELETE FROM locacoes WHERE id=%s", (rental_id,))
            self._require_row(cursor, "Locação")

    def rental_chart_data(self) -> list[dict[str, Any]]:
        with self._cursor() as cursor:
            cursor.execute(
                """
                SELECT DATE_FORMAT(data_locacao, '%Y-%m') AS periodo,
                       COUNT(*) AS quantidade,
                       COALESCE(SUM(valor_locacao + valor_multa), 0) AS receita
                FROM locacoes
                WHERE data_locacao >= DATE_SUB(CURDATE(), INTERVAL 5 MONTH)
                GROUP BY DATE_FORMAT(data_locacao, '%Y-%m')
                ORDER BY periodo
                """
            )
            return cursor.fetchall()

    @staticmethod
    def _mark_overdue(cursor: MySQLCursorDict) -> None:
        cursor.execute(
            """
            UPDATE locacoes
            SET status='ATRASADO'
            WHERE status='EM_ANDAMENTO' AND data_devolucao_prevista < %s
            """,
            (date.today(),),
        )

    @staticmethod
    def _require_row(cursor: MySQLCursorDict, entity: str) -> None:
        if cursor.rowcount == 0:
            raise ValueError(f"{entity} não encontrado.")

    @staticmethod
    def _require_updated(
        cursor: MySQLCursorDict, table: str, record_id: int, entity: str
    ) -> None:
        if cursor.rowcount == 0:
            cursor.execute(f"SELECT id FROM {table} WHERE id=%s", (record_id,))
            if cursor.fetchone() is None:
                raise ValueError(f"{entity} não encontrado.")
