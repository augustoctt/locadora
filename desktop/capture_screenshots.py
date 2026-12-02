"""Captura as telas Tkinter reais com registros locais de demonstração."""

from datetime import date
from decimal import Decimal
from pathlib import Path
import subprocess
import tempfile
import tkinter as tk
import time

from PIL import Image, ImageDraw, ImageFont, ImageGrab

from .database import DatabaseManager
from .gui import (
    CustomerAccessWindow,
    CustomerWindow,
    LoginWindow,
    MainWindow,
)


class DemoCoverArtService:
    """Cria capas ilustrativas para as capturas sem usar arte de outros discos."""

    def __init__(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory(
            prefix="groove-demo-covers-"
        )
        self.cache_directory = Path(self.temporary_directory.name)

    def cached_path(self, disc):
        path = self.cache_directory / f'disco-{disc["id"]}.jpg'
        if path.exists():
            return path
        image = Image.new("RGB", (480, 600), "#21143e")
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 480, 270), fill="#5b21b6")
        draw.ellipse((140, 50, 340, 250), fill="#f3c969")
        draw.ellipse((185, 95, 295, 205), fill="#21143e")
        draw.rectangle((0, 270, 480, 600), fill="#f5f0e8")
        try:
            font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            font = ImageFont.truetype(font_path, size=27)
            small_font = ImageFont.truetype(font_path, size=18)
        except OSError:
            font = ImageFont.load_default(size=30)
            small_font = ImageFont.load_default(size=20)
        draw.text((28, 310), "CAPA ILUSTRATIVA", fill="#5b21b6", font=small_font)
        draw.text((28, 365), disc["titulo"][:28], fill="#21143e", font=font)
        draw.text((28, 420), disc["artista"][:32], fill="#4b5563", font=small_font)
        image.save(path, format="JPEG", quality=88)
        return path

    def fetch_cover(self, _disc, _database):
        return None

    def cleanup(self) -> None:
        self.temporary_directory.cleanup()


class DemoDatabase(DatabaseManager):
    """Fornece dados fixos para ilustrar a interface sem acessar o MySQL."""

    def list_discs(self):
        return [
            {
                "id": 1, "titulo": "Clube da Esquina", "artista": "Milton Nascimento",
                "genero": "MPB", "ano_lancamento": 1972, "codigo_catalogo": "CAT-001",
                "valor_diaria": Decimal("4.00"),
            },
            {
                "id": 2, "titulo": "Construção", "artista": "Chico Buarque",
                "genero": "MPB", "ano_lancamento": 1971, "codigo_catalogo": "CAT-002",
                "valor_diaria": Decimal("3.50"),
            },
        ]

    def list_clients(self):
        return [
            {
                "id": 1, "nome": "Ana Souza", "email": "ana@example.com",
                "data_cadastro": date.today().isoformat(), "bloqueado_ate": None,
            },
            {
                "id": 2, "nome": "Rafael Lima", "email": "rafael@example.com",
                "data_cadastro": date.today().isoformat(), "bloqueado_ate": None,
            },
        ]

    def list_rentals(self):
        return [
            {
                "id": 1, "disco": "Clube da Esquina", "cliente": "Ana Souza",
                "data_locacao": "2026-11-25", "data_devolucao_prevista": "2026-11-30",
                "data_devolucao_efetiva": None, "valor_locacao": Decimal("20.00"),
                "valor_multa": Decimal("0.00"), "status": "ATRASADO",
            },
            {
                "id": 2, "disco": "Construção", "cliente": "Rafael Lima",
                "data_locacao": "2026-11-28", "data_devolucao_prevista": "2026-12-03",
                "data_devolucao_efetiva": None, "valor_locacao": Decimal("17.50"),
                "valor_multa": Decimal("0.00"), "status": "EM_ANDAMENTO",
            },
        ]

    def list_available_discs(self):
        return [
            {**disc, "disponivel": disc["id"] != 1}
            for disc in self.list_discs()
        ]

    def list_customer_rentals(self, _client_id):
        return [
            {
                "id": 1, "disco": "Clube da Esquina", "data_locacao": "2026-11-28",
                "data_devolucao_prevista": "2026-12-03",
                "data_devolucao_efetiva": None, "valor_locacao": Decimal("17.50"),
                "valor_multa": Decimal("0.00"), "status": "EM_ANDAMENTO",
            }
        ]

    def rental_chart_data(self):
        return [
            {"periodo": month, "quantidade": count, "receita": Decimal(amount)}
            for month, count, amount in (
                ("2026-07", 8, "142.00"),
                ("2026-08", 12, "224.00"),
                ("2026-09", 10, "185.00"),
                ("2026-10", 15, "298.00"),
                ("2026-11", 18, "354.00"),
                ("2026-12", 6, "112.00"),
            )
        ]


def _capture(window: tk.Misc, path: Path) -> None:
    window.update_idletasks()
    window.update()
    time.sleep(0.35)
    left = window.winfo_rootx()
    top = window.winfo_rooty()
    width = window.winfo_width()
    height = window.winfo_height()
    try:
        ImageGrab.grab(bbox=(left, top, left + width, top + height)).save(path)
    except OSError as error:
        try:
            with tempfile.NamedTemporaryFile(suffix=".xwd") as xwd_file:
                subprocess.run(
                    [
                        "xwd", "-id", str(window.winfo_id()), "-silent",
                        "-out", xwd_file.name,
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                ppm = subprocess.run(
                    ["xwdtopnm", xwd_file.name],
                    check=True,
                    capture_output=True,
                )
            png = subprocess.run(
                ["pnmtopng"],
                input=ppm.stdout,
                check=True,
                capture_output=True,
            )
            path.write_bytes(png.stdout)
        except (FileNotFoundError, subprocess.CalledProcessError) as capture_error:
            raise RuntimeError(
                "O servidor gráfico não permitiu capturar a tela. "
                "Execute em uma sessão desktop com captura X11 habilitada."
            ) from capture_error


def main() -> None:
    output = Path(__file__).parent / "docs"
    output.mkdir(exist_ok=True)

    login_root = tk.Tk()
    LoginWindow(
        login_root, DemoDatabase(), lambda _username: None, lambda: None
    )
    login_root.geometry("+180+40")
    _capture(login_root, output / "tela_login.png")
    login_root.destroy()

    customer_login_root = tk.Tk()
    customer_login_root.withdraw()
    customer_access = CustomerAccessWindow(
        customer_login_root, DemoDatabase(), lambda _client_id, _email: None
    )
    customer_access.window.geometry("+180+130")
    _capture(
        customer_access.window, output / "tela_cliente_acesso.png"
    )
    customer_access.window.destroy()

    root = tk.Tk()
    root.withdraw()
    app = MainWindow(root, DemoDatabase(), "admin", root.destroy)
    app.window.geometry("1300x720+25+25")
    _capture(app.window, output / "tela_principal.png")
    app._show_view("rentals")
    _capture(app.window, output / "tela_locacoes.png")
    app._show_view("report")
    _capture(app.window, output / "tela_relatorio.png")
    app._show_view("dashboard")
    _capture(app.window, output / "tela_dashboard.png")
    app.window.destroy()

    demo_covers = DemoCoverArtService()
    customer = CustomerWindow(
        root, DemoDatabase(), demo_covers, 1, "ana@example.com",
        root.destroy,
    )
    customer.window.geometry("1300x720+25+25")
    customer.catalog_tree.selection_set("2")
    customer._select_catalog_disc(None)
    _capture(customer.window, output / "tela_cliente.png")
    customer._show_view("history")
    _capture(customer.window, output / "tela_cliente_locacoes.png")
    customer.window.destroy()
    root.destroy()
    demo_covers.cleanup()
    print(f"Capturas de tela salvas em {output}")


if __name__ == "__main__":
    main()
