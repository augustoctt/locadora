"""Janelas e telas Tkinter da locadora de discos."""

from datetime import date
from decimal import Decimal, InvalidOperation
import logging
from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable

import mysql.connector
from PIL import Image, ImageTk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from .covers import CoverArtService
from .database import DatabaseManager


GROOVE_COLORS = {
    "blue": "#284a5d",
    "orange": "#e56b3f",
    "cream": "#f7f4ed",
    "paper": "#fffdf8",
    "ink": "#17202a",
    "muted": "#6d7885",
    "line": "#e7e1d7",
}


def _configure_form_styles(window: tk.Misc) -> None:
    window.configure(bg=GROOVE_COLORS["blue"])
    style = ttk.Style(window)
    style.theme_use("clam")
    style.configure(
        "TLabel", background=GROOVE_COLORS["paper"], foreground=GROOVE_COLORS["ink"]
    )
    style.configure(
        "TEntry", padding=10, fieldbackground="#ffffff", foreground=GROOVE_COLORS["ink"]
    )


class LoginWindow:
    """Janela de autenticação que abre a janela administrativa."""

    def __init__(
        self,
        root: tk.Tk,
        database: DatabaseManager,
        on_login: Callable[[str], None],
        on_customer_access: Callable[[], None] | None = None,
    ) -> None:
        self.root = root
        self.database = database
        self.on_login = on_login
        self.on_customer_access = on_customer_access
        self.root.title("Groove | Acesso administrativo")
        self.root.geometry("480x600")
        self.root.resizable(False, False)
        _configure_form_styles(self.root)
        self._build()

    def _build(self) -> None:
        frame = tk.Frame(
            self.root, bg=GROOVE_COLORS["paper"], padx=36, pady=32,
            highlightbackground=GROOVE_COLORS["line"], highlightthickness=1,
        )
        frame.pack(expand=True, fill="x", padx=38, pady=32)
        brand = tk.Frame(frame, bg=GROOVE_COLORS["paper"])
        brand.pack(fill="x", pady=(0, 24))
        tk.Label(
            brand, text="●", bg=GROOVE_COLORS["orange"], fg="white",
            font=("TkDefaultFont", 16, "bold"), width=2, height=1,
        ).pack(side="left", padx=(0, 10))
        tk.Label(
            brand, text="GROOVE", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["blue"], font=("TkDefaultFont", 19, "bold"),
        ).pack(side="left")
        tk.Label(
            frame, text="Acesso administrativo", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["ink"], font=("TkDefaultFont", 19, "bold"),
        ).pack(anchor="w")
        tk.Label(
            frame, text="Entre para gerenciar a locadora de discos.",
            bg=GROOVE_COLORS["paper"], fg=GROOVE_COLORS["muted"],
            font=("TkDefaultFont", 10),
        ).pack(anchor="w", pady=(5, 22))

        tk.Label(
            frame, text="Usuário", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["muted"], font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.username = ttk.Entry(frame)
        self.username.pack(fill="x", pady=(5, 14))
        tk.Label(
            frame, text="Senha", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["muted"], font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.password = ttk.Entry(frame, show="•")
        self.password.pack(fill="x", pady=(5, 18))
        self.password.bind("<Return>", lambda _event: self._submit())
        tk.Button(
            frame,
            text="Entrar como administrador",
            command=self._submit,
            background=GROOVE_COLORS["orange"],
            foreground="#ffffff",
            activebackground="#ce5932",
            activeforeground="#ffffff",
            borderwidth=0,
            padx=14,
            pady=11,
            font=("TkDefaultFont", 10, "bold"),
            cursor="hand2",
        ).pack(fill="x")
        if self.on_customer_access:
            tk.Label(
                frame, text="ou", bg=GROOVE_COLORS["paper"],
                fg=GROOVE_COLORS["muted"], font=("TkDefaultFont", 9),
            ).pack(pady=9)
            tk.Button(
                frame, text="Acessar biblioteca como cliente",
                command=self.on_customer_access,
                background="#edf0ef", foreground=GROOVE_COLORS["blue"],
                activebackground="#dce4e2", activeforeground=GROOVE_COLORS["blue"],
                borderwidth=0, padx=14, pady=10,
                font=("TkDefaultFont", 10, "bold"), cursor="hand2",
            ).pack(fill="x")
        self.username.focus_set()

    def _submit(self) -> None:
        username = self.username.get().strip()
        try:
            authenticated = self.database.authenticate(username, self.password.get())
        except mysql.connector.Error as error:
            logging.getLogger("locadora").exception("Falha durante a autenticação.")
            messagebox.showerror("Erro de banco de dados", str(error), parent=self.root)
            return
        if not authenticated:
            messagebox.showerror(
                "Acesso negado", "Usuário ou senha inválidos.", parent=self.root
            )
            self.password.delete(0, tk.END)
            return
        self.root.withdraw()
        self.on_login(username)


class MainWindow:
    """Janela administrativa com navegação lateral e páginas de gestão."""

    COLORS = {
        "blue": "#284a5d",
        "orange": "#e56b3f",
        "cream": "#f7f4ed",
        "paper": "#fffdf8",
        "ink": "#17202a",
        "muted": "#6d7885",
        "line": "#e7e1d7",
        "green": "#327b62",
        "red": "#b34c43",
    }

    def __init__(
        self,
        root: tk.Tk,
        database: DatabaseManager,
        username: str,
        on_close: Callable[[], None],
    ) -> None:
        self.root = root
        self.database = database
        self.username = username
        self.on_close = on_close
        self.window = tk.Toplevel(root)
        self.window.title(f"Groove | Locadora de discos — {username}")
        self.window.geometry("1300x720")
        self.window.minsize(1000, 600)
        self.window.configure(bg=self.COLORS["cream"])
        self.window.protocol("WM_DELETE_WINDOW", self._close)
        self.logger = logging.getLogger("locadora")
        self._configure_style()
        self._build()
        self.refresh_all()

    def _configure_style(self) -> None:
        style = ttk.Style(self.window)
        style.theme_use("clam")
        style.configure("TFrame", background=self.COLORS["cream"])
        style.configure("App.TFrame", background=self.COLORS["cream"])
        style.configure("Page.TFrame", background=self.COLORS["cream"])
        style.configure(
            "TLabel", background=self.COLORS["cream"], foreground=self.COLORS["ink"]
        )
        style.configure(
            "Title.TLabel", font=("TkDefaultFont", 23, "bold"),
            background=self.COLORS["cream"], foreground=self.COLORS["blue"],
        )
        style.configure(
            "Header.TLabel", font=("TkDefaultFont", 16, "bold"),
            background=self.COLORS["cream"], foreground=self.COLORS["ink"],
        )
        style.configure(
            "Accent.TButton",
            background=self.COLORS["orange"],
            foreground="#ffffff",
            padding=(14, 9),
            font=("TkDefaultFont", 10, "bold"),
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#ce5932")],
            foreground=[("disabled", "#eeeeee")],
        )
        style.configure(
            "Treeview",
            rowheight=34,
            background=self.COLORS["paper"],
            fieldbackground=self.COLORS["paper"],
            foreground=self.COLORS["ink"],
            borderwidth=0,
            font=("TkDefaultFont", 10),
        )
        style.configure(
            "Treeview.Heading",
            font=("TkDefaultFont", 9, "bold"),
            background=self.COLORS["cream"],
            foreground=self.COLORS["muted"],
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", self.COLORS["blue"])],
            foreground=[("selected", "#ffffff")],
        )
        style.configure("TEntry", padding=9, fieldbackground=self.COLORS["paper"])
        style.configure(
            "TCombobox", padding=8, fieldbackground=self.COLORS["paper"]
        )

    def _build(self) -> None:
        shell = tk.Frame(self.window, bg=self.COLORS["cream"])
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg=self.COLORS["blue"], width=238)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = tk.Frame(sidebar, bg=self.COLORS["blue"])
        brand.pack(fill="x", padx=22, pady=(28, 38))
        tk.Label(
            brand, text="●", bg=self.COLORS["orange"], fg="white",
            font=("TkDefaultFont", 16, "bold"), width=2, height=1,
        ).pack(side="left", padx=(0, 11))
        brand_text = tk.Frame(brand, bg=self.COLORS["blue"])
        brand_text.pack(side="left")
        tk.Label(
            brand_text, text="GROOVE", bg=self.COLORS["blue"], fg="white",
            font=("TkDefaultFont", 13, "bold"),
        ).pack(anchor="w")
        tk.Label(
            brand_text, text="GESTÃO DA LOCADORA", bg=self.COLORS["blue"],
            fg="#b8c5cb", font=("TkDefaultFont", 7, "bold"),
        ).pack(anchor="w")

        self.view_buttons: dict[str, tk.Button] = {}
        nav_items = (
            ("dashboard", "⌂   Visão geral"),
            ("discs", "◉   Catálogo"),
            ("clients", "♙   Clientes"),
            ("rentals", "↻   Locações"),
            ("report", "▥   Relatórios"),
        )
        for key, label in nav_items:
            button = tk.Button(
                sidebar,
                text=label,
                command=lambda selected=key: self._show_view(selected),
                anchor="w",
                padx=17,
                pady=12,
                borderwidth=0,
                relief="flat",
                bg=self.COLORS["blue"],
                fg="#c7d2d6",
                activebackground="#3e5e70",
                activeforeground="white",
                font=("TkDefaultFont", 10),
                cursor="hand2",
                highlightthickness=0,
                takefocus=False,
            )
            button.pack(fill="x", padx=12, pady=3)
            self.view_buttons[key] = button

        sidebar_footer = tk.Frame(sidebar, bg=self.COLORS["blue"])
        sidebar_footer.pack(side="bottom", fill="x", padx=20, pady=22)
        tk.Label(
            sidebar_footer, text=f"●  {self.username}", anchor="w",
            bg=self.COLORS["blue"], fg="#c7d2d6",
            font=("TkDefaultFont", 10),
        ).pack(fill="x", pady=(0, 14))
        tk.Button(
            sidebar_footer, text="Sair da conta", command=self._close,
            anchor="w", padx=12, pady=9, borderwidth=0,
            bg="#3e5e70", fg="white", activebackground=self.COLORS["orange"],
            activeforeground="white", cursor="hand2",
        ).pack(fill="x")

        content = ttk.Frame(shell, style="App.TFrame")
        content.pack(side="left", fill="both", expand=True)
        header = ttk.Frame(content, style="App.TFrame", padding=(34, 26, 34, 18))
        header.pack(fill="x")
        heading = ttk.Frame(header, style="App.TFrame")
        heading.pack(side="left", fill="x", expand=True)
        self.page_eyebrow = tk.Label(
            heading, text="PAINEL ADMINISTRATIVO", anchor="w",
            bg=self.COLORS["cream"], fg=self.COLORS["orange"],
            font=("TkDefaultFont", 9, "bold"),
        )
        self.page_eyebrow.pack(anchor="w")
        self.page_title = ttk.Label(heading, text="Visão geral", style="Title.TLabel")
        self.page_title.pack(anchor="w", pady=(4, 0))
        ttk.Button(
            header, text="Atualizar dados", command=self.refresh_all
        ).pack(side="right", anchor="n", pady=12)

        self.page_container = ttk.Frame(content, style="App.TFrame", padding=(34, 6, 34, 28))
        self.page_container.pack(fill="both", expand=True)
        self.pages: dict[str, ttk.Frame] = {}
        for key in ("dashboard", "discs", "clients", "rentals", "report"):
            page = ttk.Frame(self.page_container, style="Page.TFrame", padding=22)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page
        self.page_container.rowconfigure(0, weight=1)
        self.page_container.columnconfigure(0, weight=1)

        self.dashboard_tab = self.pages["dashboard"]
        self.disc_tab = self.pages["discs"]
        self.client_tab = self.pages["clients"]
        self.rental_tab = self.pages["rentals"]
        self.chart_tab = self.pages["report"]
        self._build_dashboard()
        self._build_disc_tab()
        self._build_client_tab()
        self._build_rental_tab()
        self._build_chart_tab()
        self._show_view("dashboard")

    def _build_dashboard(self) -> None:
        ttk.Label(
            self.dashboard_tab, text="Resumo da locadora", style="Header.TLabel"
        ).pack(anchor="w", pady=(0, 18))
        cards = ttk.Frame(self.dashboard_tab, style="Page.TFrame")
        cards.pack(fill="x", pady=(0, 24))
        self.dashboard_values: dict[str, ttk.Label] = {}
        for index, (key, title) in enumerate((
            ("discs", "Discos no catálogo"),
            ("clients", "Clientes cadastrados"),
            ("active", "Locações ativas"),
            ("revenue", "Receita registrada"),
        )):
            card = tk.Frame(
                cards, bg=self.COLORS["paper"], highlightbackground=self.COLORS["line"],
                highlightthickness=1, padx=18, pady=16,
            )
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 10, 0))
            cards.columnconfigure(index, weight=1, uniform="dashboard-card")
            tk.Label(
                card, text=title, bg=self.COLORS["paper"], fg=self.COLORS["muted"],
                font=("TkDefaultFont", 9),
            ).pack(anchor="w")
            value = tk.Label(
                card, text="—", bg=self.COLORS["paper"], fg=self.COLORS["ink"],
                font=("TkDefaultFont", 22, "bold"),
            )
            value.pack(anchor="w", pady=(8, 0))
            self.dashboard_values[key] = value
        section = ttk.Frame(self.dashboard_tab, style="Page.TFrame")
        section.pack(fill="both", expand=True)
        title_row = ttk.Frame(section, style="Page.TFrame")
        title_row.pack(fill="x", pady=(0, 10))
        ttk.Label(title_row, text="Atividade recente", style="Header.TLabel").pack(
            side="left"
        )
        ttk.Label(
            title_row, text="Últimas locações cadastradas",
            foreground=self.COLORS["muted"],
        ).pack(side="right", pady=(5, 0))
        self.recent_rentals_tree = self._tree(
            section,
            ("disco", "cliente", "data", "status"),
            ("Disco", "Cliente", "Data", "Situação"),
            (260, 220, 150, 150),
        )
        self.recent_rentals_tree.tag_configure(
            "ATRASADO", foreground=self.COLORS["red"]
        )
        self.recent_rentals_tree.tag_configure(
            "EM_ANDAMENTO", foreground=self.COLORS["green"]
        )

    def _show_view(self, key: str) -> None:
        titles = {
            "dashboard": "Visão geral",
            "discs": "Catálogo de discos",
            "clients": "Clientes",
            "rentals": "Locações",
            "report": "Relatórios",
        }
        self.pages[key].tkraise()
        self.page_title.configure(text=titles[key])
        for nav_key, button in self.view_buttons.items():
            active = nav_key == key
            button.configure(
                bg="#3e5e70" if active else self.COLORS["blue"],
                fg="white" if active else "#c7d2d6",
                font=("TkDefaultFont", 10, "bold" if active else "normal"),
            )

    def _refresh_dashboard(self) -> None:
        total_discs = len(self.disc_tree.get_children())
        total_clients = len(self.client_tree.get_children())
        rentals = self.rental_tree.get_children()
        active = 0
        revenue = 0.0
        recent: list[tuple[Any, ...]] = []
        for item in rentals:
            values = self.rental_tree.item(item, "values")
            status = str(values[8])
            active += status in ("EM_ANDAMENTO", "ATRASADO")
            revenue += float(values[6])
            recent.append((values[1], values[2], values[3], status))
        self.dashboard_values["discs"].configure(text=str(total_discs))
        self.dashboard_values["clients"].configure(text=str(total_clients))
        self.dashboard_values["active"].configure(text=str(active))
        local_revenue = f"{revenue:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        self.dashboard_values["revenue"].configure(text=f"R$ {local_revenue}")
        self.recent_rentals_tree.delete(*self.recent_rentals_tree.get_children())
        for index, values in enumerate(recent[:6]):
            self.recent_rentals_tree.insert(
                "", "end", iid=f"recent-{index}", values=values, tags=(values[3],)
            )

    def _build_disc_tab(self) -> None:
        ttk.Label(self.disc_tab, text="Catálogo de discos", style="Header.TLabel").pack(
            anchor="w", pady=(0, 12)
        )
        form = ttk.Frame(self.disc_tab)
        form.pack(fill="x", pady=(0, 12))
        fields = (
            ("Título", "title"),
            ("Artista", "artist"),
            ("Gênero", "genre"),
            ("Ano", "year"),
            ("Código de catálogo", "code"),
            ("Diária (R$)", "rate"),
        )
        self.disc_fields = self._form_fields(form, fields, columns=3)
        self.disc_tree = self._tree(
            self.disc_tab,
            ("id", "titulo", "artista", "genero", "ano", "codigo", "diaria"),
            ("ID", "Título", "Artista", "Gênero", "Ano", "Código", "Diária (R$)"),
            (55, 190, 160, 115, 65, 145, 95),
        )
        self.disc_tree.bind("<<TreeviewSelect>>", self._select_disc)
        buttons = ttk.Frame(self.disc_tab)
        buttons.pack(fill="x", pady=(12, 0))
        ttk.Button(buttons, text="Novo disco", command=self._clear_disc).pack(side="left")
        ttk.Button(
            buttons, text="Salvar novo", style="Accent.TButton", command=self._create_disc
        ).pack(side="left", padx=8)
        ttk.Button(buttons, text="Salvar edição", command=self._update_disc).pack(
            side="left"
        )
        ttk.Button(buttons, text="Excluir selecionado", command=self._delete_disc).pack(
            side="right"
        )

    def _build_client_tab(self) -> None:
        ttk.Label(self.client_tab, text="Cadastro de clientes", style="Header.TLabel").pack(
            anchor="w", pady=(0, 12)
        )
        form = ttk.Frame(self.client_tab)
        form.pack(fill="x", pady=(0, 12))
        self.client_fields = self._form_fields(
            form,
            (
                ("Nome", "name"),
                ("E-mail", "email"),
                ("Senha cliente (opcional)", "password"),
            ),
            columns=3,
        )
        self.client_fields["password"].configure(show="•")
        self.client_tree = self._tree(
            self.client_tab,
            ("id", "nome", "email", "cadastro", "bloqueado"),
            ("ID", "Nome", "E-mail", "Cadastro", "Bloqueado até"),
            (60, 230, 270, 140, 150),
        )
        self.client_tree.bind("<<TreeviewSelect>>", self._select_client)
        buttons = ttk.Frame(self.client_tab)
        buttons.pack(fill="x", pady=(12, 0))
        ttk.Button(buttons, text="Novo cliente", command=self._clear_client).pack(
            side="left"
        )
        ttk.Button(
            buttons,
            text="Salvar novo",
            style="Accent.TButton",
            command=self._create_client,
        ).pack(side="left", padx=8)
        ttk.Button(buttons, text="Salvar edição", command=self._update_client).pack(
            side="left"
        )
        ttk.Button(
            buttons, text="Excluir selecionado", command=self._delete_client
        ).pack(side="right")

    def _build_rental_tab(self) -> None:
        ttk.Label(self.rental_tab, text="Locações", style="Header.TLabel").pack(
            anchor="w", pady=(0, 12)
        )
        form = ttk.Frame(self.rental_tab)
        form.pack(fill="x", pady=(0, 12))
        ttk.Label(form, text="Disco").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.disc_choice = ttk.Combobox(form, state="readonly", width=42)
        self.disc_choice.grid(row=1, column=0, sticky="ew", padx=(0, 16))
        ttk.Label(form, text="Cliente").grid(row=0, column=1, sticky="w", padx=(0, 8))
        self.client_choice = ttk.Combobox(form, state="readonly", width=38)
        self.client_choice.grid(row=1, column=1, sticky="ew", padx=(0, 16))
        ttk.Button(
            form,
            text="Registrar locação",
            style="Accent.TButton",
            command=self._create_rental,
        ).grid(row=1, column=2, sticky="ew")
        form.columnconfigure((0, 1), weight=1)
        self.rental_tree = self._tree(
            self.rental_tab,
            ("id", "disco", "cliente", "inicio", "prevista", "devolvida", "valor", "multa", "status"),
            ("ID", "Disco", "Cliente", "Locação", "Prazo", "Devolvida", "Valor (R$)", "Multa (R$)", "Status"),
            (42, 132, 125, 86, 86, 86, 80, 74, 106),
        )
        buttons = ttk.Frame(self.rental_tab)
        buttons.pack(fill="x", pady=(12, 0))
        ttk.Button(
            buttons, text="Registrar devolução", command=self._return_rental
        ).pack(side="left")
        ttk.Button(
            buttons, text="Excluir selecionada", command=self._delete_rental
        ).pack(side="left", padx=8)
        ttk.Label(
            buttons,
            text="Prazo: 5 dias · multa: 50% da diária por dia de atraso",
        ).pack(side="right")

    def _build_chart_tab(self) -> None:
        ttk.Label(
            self.chart_tab, text="Resumo de locações por período", style="Header.TLabel"
        ).pack(anchor="w", pady=(0, 4))
        ttk.Label(
            self.chart_tab,
            text="Últimos seis meses · quantidade de locações e receita registrada",
        ).pack(anchor="w", pady=(0, 8))
        self.figure = Figure(
            figsize=(9, 5), dpi=100, facecolor=self.COLORS["paper"]
        )
        self.chart_axis = self.figure.add_subplot(111)
        self.revenue_axis = self.chart_axis.twinx()
        self.chart_canvas = FigureCanvasTkAgg(self.figure, master=self.chart_tab)
        self.chart_canvas.get_tk_widget().pack(fill="both", expand=True)
        ttk.Button(
            self.chart_tab,
            text="Atualizar relatório",
            command=self._refresh_chart,
        ).pack(anchor="e", pady=(8, 0))

    @staticmethod
    def _form_fields(
        parent: ttk.Frame,
        fields: tuple[tuple[str, str], ...],
        columns: int,
    ) -> dict[str, ttk.Entry]:
        entries: dict[str, ttk.Entry] = {}
        for index, (label, key) in enumerate(fields):
            column = index % columns
            row = (index // columns) * 2
            ttk.Label(parent, text=label).grid(
                row=row, column=column, sticky="w", padx=(0, 12), pady=(0, 4)
            )
            entry = ttk.Entry(parent)
            entry.grid(
                row=row + 1,
                column=column,
                sticky="ew",
                padx=(0, 12),
                pady=(0, 8),
            )
            entries[key] = entry
        for column in range(columns):
            parent.columnconfigure(column, weight=1)
        return entries

    @staticmethod
    def _tree(
        parent: ttk.Frame,
        keys: tuple[str, ...],
        headings: tuple[str, ...],
        widths: tuple[int, ...],
    ) -> ttk.Treeview:
        wrapper = ttk.Frame(parent)
        wrapper.pack(fill="both", expand=True)
        tree = ttk.Treeview(wrapper, columns=keys, show="headings", selectmode="browse")
        scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        horizontal_scrollbar = ttk.Scrollbar(
            wrapper, orient="horizontal", command=tree.xview
        )
        tree.configure(
            yscrollcommand=scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set,
        )
        for key, heading, width in zip(keys, headings, widths):
            tree.heading(key, text=heading)
            tree.column(key, width=width, minwidth=45, anchor="w")
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        horizontal_scrollbar.pack(side="bottom", fill="x")
        return tree

    def _run(
        self,
        operation: Callable[[], Any],
        success_message: str | None = None,
    ) -> Any | None:
        try:
            result = operation()
        except mysql.connector.Error as error:
            self.logger.exception("Operação MySQL falhou.")
            messagebox.showerror("Erro de banco de dados", str(error), parent=self.window)
            return None
        except ValueError as error:
            messagebox.showwarning("Verifique os dados", str(error), parent=self.window)
            return None
        if success_message:
            messagebox.showinfo("Concluído", success_message, parent=self.window)
        return result if result is not None else True

    def _refresh_discs(self) -> None:
        records = self._run(self.database.list_discs)
        if records is None:
            return
        self.disc_tree.delete(*self.disc_tree.get_children())
        for record in records:
            self.disc_tree.insert(
                "",
                "end",
                iid=str(record["id"]),
                values=(
                    record["id"],
                    record["titulo"],
                    record["artista"],
                    record["genero"],
                    record["ano_lancamento"],
                    record["codigo_catalogo"],
                    f'{record["valor_diaria"]:.2f}',
                ),
            )
        self.disc_choice["values"] = [
            f'{record["id"]} | {record["titulo"]} — {record["artista"]}'
            for record in records
        ]

    def _refresh_clients(self) -> None:
        records = self._run(self.database.list_clients)
        if records is None:
            return
        self.client_tree.delete(*self.client_tree.get_children())
        for record in records:
            self.client_tree.insert(
                "",
                "end",
                iid=str(record["id"]),
                values=(
                    record["id"],
                    record["nome"],
                    record["email"],
                    record["data_cadastro"],
                    record["bloqueado_ate"] or "—",
                ),
            )
        self.client_choice["values"] = [
            f'{record["id"]} | {record["nome"]} — {record["email"]}'
            for record in records
        ]

    def _refresh_rentals(self) -> None:
        records = self._run(self.database.list_rentals)
        if records is None:
            return
        self.rental_tree.delete(*self.rental_tree.get_children())
        for record in records:
            self.rental_tree.insert(
                "",
                "end",
                iid=str(record["id"]),
                values=(
                    record["id"],
                    record["disco"],
                    record["cliente"],
                    record["data_locacao"],
                    record["data_devolucao_prevista"],
                    record["data_devolucao_efetiva"] or "—",
                    f'{record["valor_locacao"]:.2f}',
                    f'{record["valor_multa"]:.2f}',
                    record["status"],
                ),
            )

    def _refresh_chart(self) -> None:
        records = self._run(self.database.rental_chart_data)
        if records is None:
            return
        self.chart_axis.clear()
        self.revenue_axis.clear()
        periods = [record["periodo"] for record in records]
        counts = [record["quantidade"] for record in records]
        revenue = [float(record["receita"]) for record in records]
        self.chart_axis.bar(
            periods, counts, color=self.COLORS["orange"], label="Locações"
        )
        self.chart_axis.set_ylabel("Quantidade de locações")
        self.chart_axis.set_xlabel("Mês")
        self.chart_axis.set_title("Locações e receita mensal")
        self.chart_axis.tick_params(axis="x", rotation=25)
        self.chart_axis.grid(axis="y", alpha=0.2)
        self.revenue_axis.plot(
            periods, revenue, color=self.COLORS["blue"], marker="o",
            label="Receita (R$)"
        )
        self.revenue_axis.set_ylabel("Receita (R$)")
        handles, labels = self.chart_axis.get_legend_handles_labels()
        revenue_handles, revenue_labels = self.revenue_axis.get_legend_handles_labels()
        self.chart_axis.legend(
            handles + revenue_handles, labels + revenue_labels, loc="upper left"
        )
        self.figure.tight_layout()
        self.chart_canvas.draw()

    def refresh_all(self) -> None:
        self._refresh_discs()
        self._refresh_clients()
        self._refresh_rentals()
        self._refresh_chart()
        self._refresh_dashboard()

    @staticmethod
    def _field_values(fields: dict[str, ttk.Entry]) -> dict[str, str]:
        return {key: entry.get().strip() for key, entry in fields.items()}

    @staticmethod
    def _selected_id(tree: ttk.Treeview, entity: str) -> int | None:
        selected = tree.selection()
        if not selected:
            messagebox.showwarning(
                "Seleção necessária", f"Selecione {entity} na tabela."
            )
            return None
        return int(selected[0])

    def _clear_disc(self) -> None:
        for entry in self.disc_fields.values():
            entry.delete(0, tk.END)
        self.disc_fields["year"].insert(0, str(date.today().year))

    def _select_disc(self, _event: tk.Event) -> None:
        selected = self.disc_tree.selection()
        if not selected:
            return
        values = self.disc_tree.item(selected[0], "values")
        for key, value in zip(
            ("title", "artist", "genre", "year", "code", "rate"), values[1:]
        ):
            self.disc_fields[key].delete(0, tk.END)
            self.disc_fields[key].insert(0, value)

    def _disc_arguments(self) -> tuple[str, str, str, int, str, Decimal]:
        values = self._field_values(self.disc_fields)
        try:
            year = int(values["year"])
            daily_rate = Decimal(values["rate"].replace(",", "."))
        except (ValueError, InvalidOperation) as error:
            raise ValueError("Informe um ano e uma diária numéricos válidos.") from error
        return (
            values["title"],
            values["artist"],
            values["genre"],
            year,
            values["code"],
            daily_rate,
        )

    def _create_disc(self) -> None:
        arguments = self._disc_arguments()
        if self._run(lambda: self.database.create_disc(*arguments), "Disco cadastrado.") is not None:
            self._refresh_all_after_change()

    def _update_disc(self) -> None:
        disc_id = self._selected_id(self.disc_tree, "um disco")
        if disc_id is None:
            return
        arguments = self._disc_arguments()
        if self._run(
            lambda: self.database.update_disc(disc_id, *arguments), "Disco atualizado."
        ) is not None:
            self._refresh_all_after_change()

    def _delete_disc(self) -> None:
        disc_id = self._selected_id(self.disc_tree, "um disco")
        if disc_id is None or not messagebox.askyesno(
            "Confirmar exclusão", "Excluir o disco selecionado?", parent=self.window
        ):
            return
        if self._run(
            lambda: self.database.delete_disc(disc_id), "Disco excluído."
        ) is not None:
            self._refresh_all_after_change()

    def _clear_client(self) -> None:
        for entry in self.client_fields.values():
            entry.delete(0, tk.END)

    def _select_client(self, _event: tk.Event) -> None:
        selected = self.client_tree.selection()
        if not selected:
            return
        values = self.client_tree.item(selected[0], "values")
        for key, value in zip(("name", "email"), values[1:3]):
            self.client_fields[key].delete(0, tk.END)
            self.client_fields[key].insert(0, value)
        self.client_fields["password"].delete(0, tk.END)

    def _create_client(self) -> None:
        values = self._field_values(self.client_fields)
        if self._run(
            lambda: self.database.create_client(
                values["name"], values["email"], values["password"] or None
            ),
            "Cliente cadastrado. Compartilhe a senha inicial com ele por um canal seguro.",
        ) is not None:
            self._refresh_all_after_change()
            self._clear_client()

    def _update_client(self) -> None:
        client_id = self._selected_id(self.client_tree, "um cliente")
        if client_id is None:
            return
        values = self._field_values(self.client_fields)
        if self._run(
            lambda: self.database.update_client(
                client_id, values["name"], values["email"],
                values["password"] or None,
            ),
            "Cliente atualizado. A senha só foi alterada se você informou uma nova.",
        ) is not None:
            self._refresh_all_after_change()
            self._clear_client()

    def _delete_client(self) -> None:
        client_id = self._selected_id(self.client_tree, "um cliente")
        if client_id is None or not messagebox.askyesno(
            "Confirmar exclusão", "Excluir o cliente selecionado?", parent=self.window
        ):
            return
        if self._run(
            lambda: self.database.delete_client(client_id), "Cliente excluído."
        ) is not None:
            self._refresh_all_after_change()

    @staticmethod
    def _choice_id(choice: ttk.Combobox, entity: str) -> int:
        if choice.current() < 0:
            raise ValueError(f"Selecione {entity} antes de continuar.")
        return int(choice.get().split("|", 1)[0].strip())

    def _create_rental(self) -> None:
        try:
            disc_id = self._choice_id(self.disc_choice, "um disco")
            client_id = self._choice_id(self.client_choice, "um cliente")
        except ValueError as error:
            messagebox.showwarning("Verifique os dados", str(error), parent=self.window)
            return
        if self._run(
            lambda: self.database.create_rental(disc_id, client_id),
            "Locação registrada por cinco dias.",
        ) is not None:
            self._refresh_all_after_change()

    def _return_rental(self) -> None:
        rental_id = self._selected_id(self.rental_tree, "uma locação")
        if rental_id is None:
            return
        if self._run(
            lambda: self.database.return_rental(rental_id),
            "Devolução registrada e multa calculada.",
        ) is not None:
            self._refresh_all_after_change()

    def _delete_rental(self) -> None:
        rental_id = self._selected_id(self.rental_tree, "uma locação")
        if rental_id is None or not messagebox.askyesno(
            "Confirmar exclusão",
            "Excluir permanentemente o histórico desta locação?",
            parent=self.window,
        ):
            return
        if self._run(
            lambda: self.database.delete_rental(rental_id), "Locação excluída."
        ) is not None:
            self._refresh_all_after_change()

    def _refresh_all_after_change(self) -> None:
        self._refresh_discs()
        self._refresh_clients()
        self._refresh_rentals()
        self._refresh_chart()
        self._refresh_dashboard()

    def _close(self) -> None:
        self.window.destroy()
        self.on_close()


class CustomerAccessWindow:
    """Autenticação e cadastro independente de contas de clientes."""

    def __init__(
        self,
        root: tk.Tk,
        database: DatabaseManager,
        on_login: Callable[[int, str], None],
    ) -> None:
        self.database = database
        self.on_login = on_login
        self.window = tk.Toplevel(root)
        self.window.title("Groove | Área do cliente")
        self.window.geometry("480x430")
        self.window.resizable(False, False)
        _configure_form_styles(self.window)
        self.window.protocol("WM_DELETE_WINDOW", self._close)

        frame = tk.Frame(
            self.window, bg=GROOVE_COLORS["paper"], padx=34, pady=28,
            highlightbackground=GROOVE_COLORS["line"], highlightthickness=1,
        )
        frame.pack(fill="both", expand=True, padx=28, pady=24)
        tk.Label(
            frame, text="Biblioteca Groove", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["blue"], font=("TkDefaultFont", 20, "bold"),
        ).pack(anchor="w")
        tk.Label(
            frame, text="Entre para reservar discos e acompanhar suas locações.",
            bg=GROOVE_COLORS["paper"], fg=GROOVE_COLORS["muted"],
            font=("TkDefaultFont", 10),
        ).pack(anchor="w", pady=(5, 20))
        tk.Label(
            frame, text="E-mail", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["muted"], font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.email = ttk.Entry(frame)
        self.email.pack(fill="x", pady=(5, 13))
        tk.Label(
            frame, text="Senha", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["muted"], font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.password = ttk.Entry(frame, show="•")
        self.password.pack(fill="x", pady=(5, 17))
        self.password.bind("<Return>", lambda _event: self._login())
        tk.Button(
            frame, text="Entrar na biblioteca", command=self._login,
            bg=GROOVE_COLORS["orange"], fg="white",
            activebackground="#ce5932", activeforeground="white",
            borderwidth=0, padx=14, pady=10,
            font=("TkDefaultFont", 10, "bold"), cursor="hand2",
        ).pack(fill="x")
        tk.Button(
            frame, text="Criar conta de cliente", command=self._open_registration,
            bg="#edf0ef", fg=GROOVE_COLORS["blue"],
            activebackground="#dce4e2", activeforeground=GROOVE_COLORS["blue"],
            borderwidth=0, padx=14, pady=9,
            font=("TkDefaultFont", 10, "bold"), cursor="hand2",
        ).pack(fill="x", pady=(8, 0))

    def _login(self) -> None:
        email = self.email.get().strip()
        try:
            client_id = self.database.authenticate_customer(
                email, self.password.get()
            )
        except mysql.connector.Error as error:
            logging.getLogger("locadora").exception(
                "Falha na autenticação do cliente."
            )
            messagebox.showerror("Erro de banco de dados", str(error), parent=self.window)
            return
        if client_id is None:
            messagebox.showerror(
                "Acesso negado",
                "E-mail ou senha inválidos. Clientes cadastrados pela administração "
                "devem pedir ao administrador que defina uma senha para a conta.",
                parent=self.window,
            )
            return
        self.window.withdraw()
        self.on_login(client_id, email)

    def _open_registration(self) -> None:
        CustomerRegistrationWindow(self.window, self.database, self._registered)

    def _registered(self, client_id: int, email: str) -> None:
        self.window.withdraw()
        self.on_login(client_id, email)

    def _close(self) -> None:
        self.window.destroy()


class CustomerRegistrationWindow:
    """Formulário de criação de conta para clientes da locadora."""

    def __init__(
        self,
        parent: tk.Toplevel,
        database: DatabaseManager,
        on_registered: Callable[[int, str], None],
    ) -> None:
        self.database = database
        self.on_registered = on_registered
        self.window = tk.Toplevel(parent)
        self.window.title("Criar conta de cliente")
        self.window.geometry("460x520")
        self.window.transient(parent)
        self.window.grab_set()
        _configure_form_styles(self.window)

        frame = tk.Frame(
            self.window, bg=GROOVE_COLORS["paper"], padx=28, pady=22,
            highlightbackground=GROOVE_COLORS["line"], highlightthickness=1,
        )
        frame.pack(fill="both", expand=True, padx=22, pady=18)
        tk.Label(
            frame, text="Criar conta", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["blue"], font=("TkDefaultFont", 18, "bold"),
        ).pack(anchor="w", pady=(0, 12))
        tk.Label(
            frame, text="Nome completo", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["muted"], font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.name = ttk.Entry(frame)
        self.name.pack(fill="x", pady=(4, 8))
        tk.Label(
            frame, text="E-mail", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["muted"], font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.email = ttk.Entry(frame)
        self.email.pack(fill="x", pady=(4, 8))
        tk.Label(
            frame, text="Senha (mínimo 12 caracteres)",
            bg=GROOVE_COLORS["paper"], fg=GROOVE_COLORS["muted"],
            font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.password = ttk.Entry(frame, show="•")
        self.password.pack(fill="x", pady=(4, 8))
        tk.Label(
            frame, text="Confirme a senha", bg=GROOVE_COLORS["paper"],
            fg=GROOVE_COLORS["muted"], font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.confirmation = ttk.Entry(frame, show="•")
        self.confirmation.pack(fill="x", pady=(4, 13))
        self.confirmation.bind("<Return>", lambda _event: self._register())
        tk.Button(
            frame, text="Criar conta e entrar", command=self._register,
            bg=GROOVE_COLORS["orange"], fg="white",
            activebackground="#ce5932", activeforeground="white",
            borderwidth=0, padx=14, pady=10,
            font=("TkDefaultFont", 10, "bold"), cursor="hand2",
        ).pack(fill="x")

    def _register(self) -> None:
        email = self.email.get().strip()
        password = self.password.get()
        if password != self.confirmation.get():
            messagebox.showwarning(
                "Verifique a senha", "As senhas não coincidem.", parent=self.window
            )
            return
        try:
            client_id = self.database.register_customer(
                self.name.get().strip(), email, password
            )
        except mysql.connector.Error as error:
            logging.getLogger("locadora").exception(
                "Falha ao cadastrar uma conta de cliente."
            )
            messagebox.showerror(
                "Não foi possível criar a conta",
                "Verifique os dados e se o e-mail já está cadastrado.\n\n"
                + str(error),
                parent=self.window,
            )
            return
        except ValueError as error:
            messagebox.showwarning(
                "Verifique os dados", str(error), parent=self.window
            )
            return
        self.window.destroy()
        self.on_registered(client_id, email)


class CustomerWindow:
    """Biblioteca de capas, reservas e histórico privado do cliente autenticado."""

    COLORS = MainWindow.COLORS

    def __init__(
        self,
        root: tk.Tk,
        database: DatabaseManager,
        covers: CoverArtService,
        client_id: int,
        email: str,
        on_logout: Callable[[], None],
    ) -> None:
        self.database = database
        self.covers = covers
        self.client_id = client_id
        self.email = email
        self.on_logout = on_logout
        self.logger = logging.getLogger("locadora")
        self.cover_results: Queue[tuple[int, Any]] = Queue()
        self.cover_requests: set[int] = set()
        self.cover_unavailable: set[int] = set()
        self.discs_by_id: dict[int, dict[str, Any]] = {}
        self.cover_image: ImageTk.PhotoImage | None = None

        self.window = tk.Toplevel(root)
        self.window.title(f"Groove | Biblioteca de {email}")
        self.window.geometry("1300x720")
        self.window.minsize(1000, 600)
        self.window.configure(bg=self.COLORS["cream"])
        self.window.protocol("WM_DELETE_WINDOW", self._logout)
        self._configure_style()
        self._build()
        self.refresh_catalog()
        self.refresh_history()
        self.window.after(200, self._poll_cover_results)

    def _configure_style(self) -> None:
        style = ttk.Style(self.window)
        style.theme_use("clam")
        style.configure("TFrame", background=self.COLORS["cream"])
        style.configure("App.TFrame", background=self.COLORS["cream"])
        style.configure("Page.TFrame", background=self.COLORS["cream"])
        style.configure(
            "TLabel", background=self.COLORS["cream"], foreground=self.COLORS["ink"]
        )
        style.configure(
            "Title.TLabel", font=("TkDefaultFont", 23, "bold"),
            background=self.COLORS["cream"], foreground=self.COLORS["blue"],
        )
        style.configure(
            "Header.TLabel", font=("TkDefaultFont", 16, "bold"),
            background=self.COLORS["cream"], foreground=self.COLORS["ink"],
        )
        style.configure(
            "Accent.TButton", background=self.COLORS["orange"],
            foreground="#ffffff", padding=(14, 9),
            font=("TkDefaultFont", 10, "bold"),
        )
        style.map("Accent.TButton", background=[("active", "#ce5932")])
        style.configure(
            "Treeview", rowheight=34, background=self.COLORS["paper"],
            fieldbackground=self.COLORS["paper"], foreground=self.COLORS["ink"],
            borderwidth=0, font=("TkDefaultFont", 10),
        )
        style.configure(
            "Treeview.Heading", font=("TkDefaultFont", 9, "bold"),
            background=self.COLORS["cream"], foreground=self.COLORS["muted"],
            relief="flat",
        )
        style.map(
            "Treeview", background=[("selected", self.COLORS["blue"])],
            foreground=[("selected", "#ffffff")],
        )

    def _build(self) -> None:
        shell = tk.Frame(self.window, bg=self.COLORS["cream"])
        shell.pack(fill="both", expand=True)
        sidebar = tk.Frame(shell, bg=self.COLORS["blue"], width=238)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = tk.Frame(sidebar, bg=self.COLORS["blue"])
        brand.pack(fill="x", padx=22, pady=(28, 38))
        tk.Label(
            brand, text="●", bg=self.COLORS["orange"], fg="white",
            font=("TkDefaultFont", 16, "bold"), width=2, height=1,
        ).pack(side="left", padx=(0, 11))
        brand_text = tk.Frame(brand, bg=self.COLORS["blue"])
        brand_text.pack(side="left")
        tk.Label(
            brand_text, text="GROOVE", bg=self.COLORS["blue"], fg="white",
            font=("TkDefaultFont", 13, "bold"),
        ).pack(anchor="w")
        tk.Label(
            brand_text, text="BIBLIOTECA DE DISCOS", bg=self.COLORS["blue"],
            fg="#b8c5cb", font=("TkDefaultFont", 7, "bold"),
        ).pack(anchor="w")
        self.view_buttons: dict[str, tk.Button] = {}
        for key, label in (
            ("catalog", "◉   Catálogo"),
            ("history", "↻   Minhas locações"),
        ):
            button = tk.Button(
                sidebar, text=label,
                command=lambda selected=key: self._show_view(selected),
                anchor="w", padx=17, pady=12, borderwidth=0, relief="flat",
                bg=self.COLORS["blue"], fg="#c7d2d6",
                activebackground="#3e5e70", activeforeground="white",
                font=("TkDefaultFont", 10), cursor="hand2",
                highlightthickness=0, takefocus=False,
            )
            button.pack(fill="x", padx=12, pady=3)
            self.view_buttons[key] = button
        footer = tk.Frame(sidebar, bg=self.COLORS["blue"])
        footer.pack(side="bottom", fill="x", padx=20, pady=22)
        tk.Label(
            footer, text=f"●  {self.email}", anchor="w",
            bg=self.COLORS["blue"], fg="#c7d2d6", font=("TkDefaultFont", 9),
        ).pack(fill="x", pady=(0, 14))
        tk.Button(
            footer, text="Sair da conta", command=self._logout,
            anchor="w", padx=12, pady=9, borderwidth=0,
            bg="#3e5e70", fg="white",
            activebackground=self.COLORS["orange"], activeforeground="white",
            cursor="hand2",
        ).pack(fill="x")

        content = ttk.Frame(shell, style="App.TFrame")
        content.pack(side="left", fill="both", expand=True)
        header = ttk.Frame(content, style="App.TFrame", padding=(34, 26, 34, 18))
        header.pack(fill="x")
        heading = ttk.Frame(header, style="App.TFrame")
        heading.pack(side="left", fill="x", expand=True)
        tk.Label(
            heading, text="ÁREA DO CLIENTE", anchor="w",
            bg=self.COLORS["cream"], fg=self.COLORS["orange"],
            font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor="w")
        self.page_title = ttk.Label(
            heading, text="Catálogo de discos", style="Title.TLabel"
        )
        self.page_title.pack(anchor="w", pady=(4, 0))
        ttk.Button(
            header, text="Atualizar catálogo",
            command=self.refresh_catalog,
        ).pack(side="right", anchor="n", pady=12)
        self.page_container = ttk.Frame(
            content, style="App.TFrame", padding=(34, 6, 34, 28)
        )
        self.page_container.pack(fill="both", expand=True)
        self.pages: dict[str, ttk.Frame] = {}
        for key in ("catalog", "history"):
            page = ttk.Frame(self.page_container, style="Page.TFrame", padding=22)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page
        self.page_container.rowconfigure(0, weight=1)
        self.page_container.columnconfigure(0, weight=1)
        self.catalog_tab = self.pages["catalog"]
        self.history_tab = self.pages["history"]
        self._build_catalog_tab()
        self._build_history_tab()
        self._show_view("catalog")

    def _show_view(self, key: str) -> None:
        self.pages[key].tkraise()
        self.page_title.configure(
            text="Catálogo de discos" if key == "catalog" else "Minhas locações"
        )
        for nav_key, button in self.view_buttons.items():
            active = nav_key == key
            button.configure(
                bg="#3e5e70" if active else self.COLORS["blue"],
                fg="white" if active else "#c7d2d6",
                font=("TkDefaultFont", 10, "bold" if active else "normal"),
            )

    def _build_catalog_tab(self) -> None:
        ttk.Label(
            self.catalog_tab, text="Explore os discos e suas capas",
            style="Header.TLabel",
        ).pack(anchor="w", pady=(0, 12))
        content = ttk.Frame(self.catalog_tab)
        content.pack(fill="both", expand=True)
        listing = ttk.Frame(content)
        self.catalog_tree = MainWindow._tree(
            listing,
            ("id", "titulo", "artista", "genero", "ano", "diaria", "status"),
            ("ID", "Título", "Artista", "Gênero", "Ano", "Diária (R$)", "Disponibilidade"),
            (40, 120, 130, 70, 45, 75, 105),
        )
        self.catalog_tree.bind("<<TreeviewSelect>>", self._select_catalog_disc)
        self.preview = ttk.Frame(content, padding=14, relief="solid")
        self.preview.configure(width=320)
        self.preview.pack(side="right", fill="y")
        self.preview.pack_propagate(False)
        ttk.Label(self.preview, text="Capa do álbum", style="Header.TLabel").pack(
            anchor="w", pady=(0, 10)
        )
        self.cover_label = ttk.Label(
            self.preview,
            text="Selecione um disco",
            anchor="center",
            width=29,
            padding=10,
            relief="solid",
        )
        self.cover_label.pack(fill="both", expand=True)
        self.selected_disc_label = ttk.Label(
            self.preview, text="", wraplength=250, justify="left"
        )
        self.selected_disc_label.pack(fill="x", pady=(12, 8))
        tk.Button(
            self.preview,
            text="Reservar disco",
            background=self.COLORS["orange"],
            foreground="#ffffff",
            activebackground="#ce5932",
            activeforeground="#ffffff",
            borderwidth=0,
            padx=10,
            pady=8,
            command=self._reserve_selected,
            cursor="hand2",
        ).pack(fill="x")
        ttk.Button(
            self.preview, text="Atualizar catálogo", command=self.refresh_catalog
        ).pack(fill="x", pady=(8, 0))
        listing.pack(side="left", fill="both", expand=True, padx=(0, 16))

    def _build_history_tab(self) -> None:
        ttk.Label(
            self.history_tab, text="Histórico da sua conta",
            style="Header.TLabel",
        ).pack(anchor="w", pady=(0, 12))
        self.history_tree = MainWindow._tree(
            self.history_tab,
            ("id", "disco", "inicio", "prevista", "devolvida", "valor", "multa", "status"),
            ("ID", "Disco", "Locação", "Prazo", "Devolvida", "Valor (R$)", "Multa (R$)", "Status"),
            (50, 190, 110, 110, 110, 95, 90, 130),
        )
        ttk.Button(
            self.history_tab, text="Atualizar histórico", command=self.refresh_history
        ).pack(anchor="e", pady=(12, 0))

    def _show_error(self, title: str, error: Exception) -> None:
        self.logger.exception("%s: %s", title, error)
        messagebox.showerror(title, str(error), parent=self.window)

    def refresh_catalog(self) -> None:
        try:
            discs = self.database.list_available_discs()
        except mysql.connector.Error as error:
            self._show_error("Falha ao carregar o catálogo", error)
            return
        self.discs_by_id = {int(disc["id"]): disc for disc in discs}
        self.catalog_tree.delete(*self.catalog_tree.get_children())
        for disc in discs:
            available = bool(disc["disponivel"])
            self.catalog_tree.insert(
                "", "end", iid=str(disc["id"]),
                values=(
                    disc["id"], disc["titulo"], disc["artista"], disc["genero"],
                    disc["ano_lancamento"], f'{disc["valor_diaria"]:.2f}',
                    "Disponível" if available else "Reservado",
                ),
            )
        selected = self.catalog_tree.selection()
        if selected and selected[0] in self.discs_by_id:
            self._display_disc(self.discs_by_id[int(selected[0])])

    def _select_catalog_disc(self, _event: tk.Event) -> None:
        selected = self.catalog_tree.selection()
        if selected:
            disc = self.discs_by_id.get(int(selected[0]))
            if disc:
                self._display_disc(disc)

    def _display_disc(self, disc: dict[str, Any]) -> None:
        status = "Disponível para reserva" if disc["disponivel"] else "Já reservado"
        self.selected_disc_label.configure(
            text=(
                f'{disc["titulo"]}\n{disc["artista"]}\n'
                f'{disc["genero"]} · {disc["ano_lancamento"]}\n'
                f'Diária: R$ {disc["valor_diaria"]:.2f}\n{status}'
            )
        )
        path = self.covers.cached_path(disc)
        if path:
            self._render_cover(path)
        elif int(disc["id"]) in self.cover_unavailable:
            self._show_cover_message("Capa não encontrada")
        else:
            self._show_cover_message("Buscando capa…")
            self._request_cover(disc)

    def _request_cover(self, disc: dict[str, Any]) -> None:
        disc_id = int(disc["id"])
        if disc_id in self.cover_requests or disc_id in self.cover_unavailable:
            return
        self.cover_requests.add(disc_id)

        def fetch() -> None:
            try:
                path = self.covers.fetch_cover(disc, self.database)
                self.cover_results.put((disc_id, path))
            except Exception:
                self.logger.exception(
                    "Falha ao consultar a capa do disco %s.", disc_id
                )
                self.cover_results.put((disc_id, None))

        Thread(target=fetch, name=f"cover-{disc_id}", daemon=True).start()

    def _poll_cover_results(self) -> None:
        try:
            while True:
                disc_id, path = self.cover_results.get_nowait()
                self.cover_requests.discard(disc_id)
                if path is None:
                    self.cover_unavailable.add(disc_id)
                    selected = self.catalog_tree.selection()
                    if selected and int(selected[0]) == disc_id:
                        self._show_cover_message("Capa indisponível")
                    continue
                disc = self.discs_by_id.get(disc_id)
                if disc:
                    disc["capa_url"] = f"covers/disco-{disc_id}.jpg"
                selected = self.catalog_tree.selection()
                if selected and int(selected[0]) == disc_id:
                    self._render_cover(path)
        except Empty:
            pass
        if self.window.winfo_exists():
            self.window.after(200, self._poll_cover_results)

    def _show_cover_message(self, message: str) -> None:
        self.cover_image = None
        self.cover_label.configure(image="", text=message)

    def _render_cover(self, path: Any) -> None:
        try:
            with Image.open(path) as source:
                image = source.convert("RGB")
                image.thumbnail((260, 310), Image.Resampling.LANCZOS)
            self.cover_image = ImageTk.PhotoImage(image, master=self.window)
        except (OSError, ValueError):
            self.logger.exception("Não foi possível exibir a capa %s.", path)
            self._show_cover_message("A imagem da capa é inválida")
            return
        self.cover_label.configure(image=self.cover_image, text="")

    def _reserve_selected(self) -> None:
        selected = self.catalog_tree.selection()
        if not selected:
            messagebox.showwarning(
                "Selecione um disco", "Escolha um disco do catálogo para reservar.",
                parent=self.window,
            )
            return
        disc = self.discs_by_id.get(int(selected[0]))
        if not disc:
            return
        if not disc["disponivel"]:
            messagebox.showwarning(
                "Disco indisponível", "Este disco já está reservado.",
                parent=self.window,
            )
            return
        if not messagebox.askyesno(
            "Confirmar reserva",
            f'Reservar "{disc["titulo"]}" por cinco dias?',
            parent=self.window,
        ):
            return
        try:
            self.database.create_customer_reservation(
                int(disc["id"]), self.client_id
            )
        except mysql.connector.Error as error:
            self._show_error("Falha ao registrar a reserva", error)
            return
        except ValueError as error:
            messagebox.showwarning(
                "Não foi possível reservar", str(error), parent=self.window
            )
            self.refresh_catalog()
            return
        messagebox.showinfo(
            "Reserva confirmada",
            "O disco foi reservado por cinco dias e já aparece em Minhas locações.",
            parent=self.window,
        )
        self.refresh_catalog()
        self.refresh_history()

    def refresh_history(self) -> None:
        try:
            records = self.database.list_customer_rentals(self.client_id)
        except mysql.connector.Error as error:
            self._show_error("Falha ao carregar suas locações", error)
            return
        self.history_tree.delete(*self.history_tree.get_children())
        for record in records:
            self.history_tree.insert(
                "", "end", iid=str(record["id"]),
                values=(
                    record["id"], record["disco"], record["data_locacao"],
                    record["data_devolucao_prevista"],
                    record["data_devolucao_efetiva"] or "—",
                    f'{record["valor_locacao"]:.2f}',
                    f'{record["valor_multa"]:.2f}', record["status"],
                ),
            )

    def _logout(self) -> None:
        self.window.destroy()
        self.on_logout()


class AppGUI:
    """Coordena o ciclo de vida da janela de login e da janela principal."""

    def __init__(self, database: DatabaseManager) -> None:
        self.database = database
        self.covers = CoverArtService()
        self.root = tk.Tk()
        self.main_window: MainWindow | None = None
        self.customer_access: CustomerAccessWindow | None = None
        self.customer_window: CustomerWindow | None = None
        LoginWindow(
            self.root,
            database,
            self._open_main_window,
            self._open_customer_access,
        )

    def _open_main_window(self, username: str) -> None:
        self.main_window = MainWindow(
            self.root, self.database, username, self._return_to_admin_login
        )

    def _return_to_admin_login(self) -> None:
        self.main_window = None
        self.root.deiconify()
        self.root.lift()

    def _open_customer_access(self) -> None:
        if self.customer_access and self.customer_access.window.winfo_exists():
            self.customer_access.window.deiconify()
            self.customer_access.window.lift()
            return
        self.customer_access = CustomerAccessWindow(
            self.root, self.database, self._open_customer_window
        )

    def _open_customer_window(self, client_id: int, email: str) -> None:
        self.customer_window = CustomerWindow(
            self.root,
            self.database,
            self.covers,
            client_id,
            email,
            self._return_to_customer_login,
        )

    def _return_to_customer_login(self) -> None:
        if self.customer_access and self.customer_access.window.winfo_exists():
            self.customer_access.window.deiconify()
            self.customer_access.window.lift()

    def run(self) -> None:
        self.root.mainloop()
