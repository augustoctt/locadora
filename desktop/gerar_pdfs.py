"""Gera a documentação técnica e os slides da apresentação em PDF."""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Flowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"
PURPLE = colors.HexColor("#e56b3f")
DARK = colors.HexColor("#17202a")
MUTED = colors.HexColor("#6d7885")
LIGHT = colors.HexColor("#f7f4ed")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold",
    fontSize=30, leading=36, textColor=DARK, alignment=TA_CENTER, spaceAfter=12,
))
styles.add(ParagraphStyle(
    name="CoverSub", parent=styles["Normal"], fontSize=14, leading=20,
    textColor=MUTED, alignment=TA_CENTER,
))
styles.add(ParagraphStyle(
    name="Section", parent=styles["Heading1"], fontName="Helvetica-Bold",
    fontSize=18, leading=23, textColor=PURPLE, spaceBefore=8, spaceAfter=10,
))
styles.add(ParagraphStyle(
    name="Subsection", parent=styles["Heading2"], fontSize=12,
    textColor=DARK, spaceBefore=8, spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="BodyPT", parent=styles["BodyText"], fontSize=9.5, leading=14,
    textColor=DARK, spaceAfter=6,
))
styles.add(ParagraphStyle(
    name="SmallPT", parent=styles["BodyText"], fontSize=8, leading=11,
    textColor=MUTED, spaceAfter=3,
))
styles.add(ParagraphStyle(
    name="SlideTitle", parent=styles["Heading1"], fontSize=25, leading=30,
    textColor=PURPLE, spaceAfter=15,
))
styles.add(ParagraphStyle(
    name="SlideBody", parent=styles["BodyText"], fontSize=16, leading=24,
    textColor=DARK, leftIndent=12, bulletIndent=0, spaceAfter=12,
))


def p(text: str, style: str = "BodyPT") -> Paragraph:
    return Paragraph(text, styles[style])


def fit_image(path: Path, width: float) -> Image:
    image = Image(str(path), width=width)
    image.drawHeight = width * image.imageHeight / image.imageWidth
    return image


class UmlDiagram(Flowable):
    """Diagrama UML simplificado desenhado em vetor no PDF."""

    def __init__(self) -> None:
        super().__init__()
        self.width = 170 * mm
        self.height = 109 * mm

    def draw(self) -> None:
        canvas = self.canv
        boxes = [
            (2, 38, 51, 35, "DatabaseManager", "MySQL / regras"),
            (60, 88, 54, 18, "AppGUI", "coordena janelas"),
            (60, 67, 54, 18, "LoginWindow", "acesso admin"),
            (60, 46, 54, 18, "CustomerAccess", "login / cadastro"),
            (60, 25, 54, 18, "CustomerWindow", "capas / reserva"),
            (60, 4, 54, 18, "MainWindow", "admin / relatório"),
            (122, 88, 46, 18, "Disco", "catálogo"),
            (122, 65, 46, 18, "Cliente", "conta / histórico"),
            (122, 42, 46, 18, "Locacao", "prazo / multa"),
            (122, 19, 46, 18, "CoverArtService", "MusicBrainz / CAA"),
        ]
        canvas.setStrokeColor(colors.HexColor("#9ca3af"))
        canvas.setLineWidth(1)
        for x, y, width, height, title, detail in boxes:
            canvas.setFillColor(LIGHT)
            canvas.roundRect(x * mm, y * mm, width * mm, height * mm, 3 * mm, fill=1)
            canvas.setFillColor(PURPLE)
            canvas.setFont("Helvetica-Bold", 6.5 if len(title) > 13 else 8)
            canvas.drawCentredString((x + width / 2) * mm, (y + height - 8) * mm, title)
            canvas.setFillColor(DARK)
            canvas.setFont("Helvetica", 6.5)
            canvas.drawCentredString((x + width / 2) * mm, (y + 6) * mm, detail)
        canvas.setStrokeColor(MUTED)
        canvas.line(87 * mm, 88 * mm, 87 * mm, 85 * mm)
        canvas.line(87 * mm, 67 * mm, 87 * mm, 64 * mm)
        canvas.line(87 * mm, 46 * mm, 87 * mm, 43 * mm)
        canvas.line(53 * mm, 55 * mm, 60 * mm, 34 * mm)
        canvas.line(53 * mm, 50 * mm, 60 * mm, 13 * mm)
        canvas.line(114 * mm, 34 * mm, 122 * mm, 28 * mm)
        canvas.setFont("Helvetica", 6)
        canvas.setFillColor(MUTED)
        canvas.drawString(116 * mm, 46 * mm, "1 : *")
        canvas.drawString(116 * mm, 69 * mm, "1 : *")


class ScreenWireframe(Flowable):
    """Esboço vetorial para ambientes sem permissão de captura de tela."""

    def __init__(
        self, width: float, main_window: bool, report_window: bool = False
    ) -> None:
        super().__init__()
        self.width = width
        self.height = width * (0.64 if main_window else 0.78)
        self.main_window = main_window
        self.report_window = report_window

    def draw(self) -> None:
        canvas = self.canv
        width, height = self.width, self.height
        canvas.setFillColor(colors.white)
        canvas.setStrokeColor(colors.HexColor("#9ca3af"))
        canvas.roundRect(0, 0, width, height, 3 * mm, fill=1)
        if not self.main_window:
            canvas.setFillColor(DARK)
            canvas.roundRect(0, height - 12 * mm, width, 12 * mm, 3 * mm, fill=1)
            canvas.setFillColor(colors.white)
            canvas.setFont("Helvetica-Bold", 8)
            canvas.drawCentredString(width / 2, height - 7.5 * mm, "GROOVE")
            canvas.setFillColor(MUTED)
            canvas.setFont("Helvetica", 6)
            canvas.drawCentredString(width / 2, height - 18 * mm, "Acesso administrativo")
            for label, top in (("Usuário", height - 24 * mm), ("Senha", height - 34 * mm)):
                canvas.drawString(8 * mm, top, label)
                canvas.setFillColor(LIGHT)
                canvas.roundRect(8 * mm, top - 7 * mm, width - 16 * mm, 6 * mm, 1 * mm, fill=1)
                canvas.setFillColor(MUTED)
            canvas.setFillColor(PURPLE)
            canvas.roundRect(8 * mm, 5 * mm, width - 16 * mm, 7 * mm, 1 * mm, fill=1)
            canvas.setFillColor(colors.white)
            canvas.setFont("Helvetica-Bold", 6)
            canvas.drawCentredString(width / 2, 7.5 * mm, "Entrar")
            return

        canvas.setFillColor(LIGHT)
        canvas.roundRect(0, 0, width, height, 3 * mm, fill=1)
        canvas.setFillColor(PURPLE)
        canvas.rect(0, height - 12 * mm, width, 12 * mm, fill=1)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(6 * mm, height - 8 * mm, "Groove  |  Gestão da locadora")
        tab_y = height - 20 * mm
        tabs = ("Discos", "Clientes", "Locações", "Relatório")
        tab_width = (width - 12 * mm) / len(tabs)
        selected_tab = 3 if self.report_window else 0
        for index, label in enumerate(tabs):
            canvas.setFillColor(
                colors.white if index == selected_tab else colors.HexColor("#e5e7eb")
            )
            canvas.roundRect(6 * mm + index * tab_width, tab_y, tab_width - 1 * mm, 7 * mm, 1 * mm, fill=1)
            canvas.setFillColor(DARK)
            canvas.setFont("Helvetica", 6)
            canvas.drawCentredString(6 * mm + (index + 0.5) * tab_width, tab_y + 2.5 * mm, label)
        canvas.setFillColor(DARK)
        canvas.setFont("Helvetica-Bold", 8)
        if self.report_window:
            canvas.drawString(7 * mm, height - 28 * mm, "Resumo de locações por período")
            left, bottom = 17 * mm, 24 * mm
            plot_width, plot_height = width - 35 * mm, height - 61 * mm
            canvas.setStrokeColor(MUTED)
            canvas.line(left, bottom, left, bottom + plot_height)
            canvas.line(left, bottom, left + plot_width, bottom)
            points = []
            for index, value in enumerate((8, 12, 10, 15, 18, 6)):
                x = left + (index + 0.2) * plot_width / 6
                bar_height = value / 20 * plot_height
                canvas.setFillColor(PURPLE)
                canvas.rect(x, bottom, plot_width / 10, bar_height, fill=1)
                point = (x + plot_width / 20, bottom + (value + 1) / 22 * plot_height)
                points.append(point)
                canvas.setFillColor(MUTED)
                canvas.setFont("Helvetica", 5)
                canvas.drawCentredString(
                    point[0], bottom - 4 * mm, f"20{7 + index:02d}-0{index + 7:02d}"
                )
            canvas.setStrokeColor(colors.HexColor("#059669"))
            for first, second in zip(points, points[1:]):
                canvas.line(first[0], first[1], second[0], second[1])
            canvas.setFillColor(colors.HexColor("#059669"))
            for x, y in points:
                canvas.circle(x, y, 1 * mm, fill=1)
            canvas.setFillColor(PURPLE)
            canvas.rect(width - 30 * mm, height - 32 * mm, 3 * mm, 2 * mm, fill=1)
            canvas.setFillColor(DARK)
            canvas.setFont("Helvetica", 5)
            canvas.drawString(width - 26 * mm, height - 32 * mm, "Locações")
            canvas.setFillColor(colors.HexColor("#059669"))
            canvas.circle(width - 28.5 * mm, height - 37 * mm, 1 * mm, fill=1)
            canvas.setFillColor(DARK)
            canvas.drawString(width - 26 * mm, height - 38 * mm, "Receita (R$)")
            return
        canvas.drawString(7 * mm, height - 28 * mm, "Catálogo de discos")
        form_y = height - 39 * mm
        for index, label in enumerate(("Título", "Artista", "Gênero", "Ano", "Código", "Diária")):
            x = 7 * mm + (index % 3) * ((width - 18 * mm) / 3)
            y = form_y - (index // 3) * 11 * mm
            canvas.setFillColor(MUTED)
            canvas.setFont("Helvetica", 5)
            canvas.drawString(x, y + 4 * mm, label)
            canvas.setFillColor(colors.white)
            canvas.roundRect(x, y, (width - 24 * mm) / 3, 3 * mm, 0.6 * mm, fill=1)
        table_y = 20 * mm
        canvas.setFillColor(colors.HexColor("#ddd6fe"))
        canvas.rect(7 * mm, table_y + 19 * mm, width - 14 * mm, 5 * mm, fill=1)
        scale = width / (166 * mm)
        for label, x in (("Título", 9), ("Artista", 47), ("Gênero", 84), ("Ano", 111), ("Código", 126), ("Diária", 153)):
            canvas.setFillColor(DARK)
            canvas.setFont("Helvetica-Bold", 5)
            canvas.drawString(x * mm * scale, table_y + 21 * mm, label)
        rows = (("Clube da Esquina", "Milton Nascimento", "MPB", "1972", "CAT-001", "4,00"),
                ("Construção", "Chico Buarque", "MPB", "1971", "CAT-002", "3,50"))
        for row_index, row in enumerate(rows):
            y = table_y + 13 * mm - row_index * 7 * mm
            canvas.setFillColor(colors.white)
            canvas.rect(7 * mm, y, width - 14 * mm, 6 * mm, fill=1)
            for value, x in zip(row, (9, 47, 84, 111, 126, 153)):
                canvas.setFillColor(DARK)
                canvas.setFont("Helvetica", 5)
                canvas.drawString(x * mm * scale, y + 2 * mm, value)
        canvas.setFillColor(PURPLE)
        canvas.roundRect(width - 43 * mm, 5 * mm, 36 * mm, 7 * mm, 1 * mm, fill=1)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 5)
        canvas.drawCentredString(width - 25 * mm, 7.5 * mm, "Salvar novo")


def screen_image(
    filename: str,
    width: float,
    main_window: bool,
    report_window: bool = False,
) -> Flowable:
    image_path = DOCS / filename
    if image_path.exists():
        return fit_image(image_path, width)
    return ScreenWireframe(width, main_window, report_window)


def footer(canvas, document) -> None:
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#e5e7eb"))
    canvas.line(18 * mm, 15 * mm, 192 * mm, 15 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 9 * mm, "Groove Desktop · Locadora de discos")
    canvas.drawRightString(192 * mm, 9 * mm, str(document.page))
    canvas.restoreState()


def make_documentation() -> None:
    output = DOCS / "documentacao.pdf"
    document = SimpleDocTemplate(
        str(output), pagesize=A4, rightMargin=20 * mm, leftMargin=20 * mm,
        topMargin=19 * mm, bottomMargin=21 * mm, title="Documentação Groove Desktop",
        author="Equipe Groove",
    )
    story = [
        Spacer(1, 30 * mm),
        p("GROOVE", "CoverTitle"),
        p("Locadora de discos · aplicação desktop", "CoverSub"),
        Spacer(1, 9 * mm),
        p("Documentação técnica", "Section"),
        p(
            "Aplicação desktop em Python, Tkinter e MySQL para administrar o catálogo "
            "de discos, clientes e locações, com área de reservas para clientes "
            "e relatório gráfico.",
            "CoverSub",
        ),
        Spacer(1, 30 * mm),
        p("Tecnologias: Python · Tkinter · MySQL · Matplotlib · ReportLab", "CoverSub"),
        PageBreak(),
        p("1. Introdução e objetivo", "Section"),
        p(
            "O Groove Desktop demonstra uma aplicação orientada a objetos para uma "
            "locadora de discos. O sistema permite que uma pessoa administradora "
            "autenticada mantenha o catálogo e os clientes, registre empréstimos e "
            "acompanhe resultados por período.",
        ),
        p("<b>Objetivos:</b> separar interface, persistência e autenticação; executar "
          "operações CRUD em MySQL; aplicar regras de locação em transações; apresentar "
          "um relatório gráfico; e registrar falhas operacionais em arquivo."),
        p("2. Requisitos e organização", "Section"),
        p("Python 3.10+, Tkinter, MySQL Server 8.0+ e as dependências de "
          "<i>requirements.txt</i>. O diretório desktop contém:"),
        Table(
            [
                [p("<b>Arquivo</b>", "SmallPT"), p("<b>Responsabilidade</b>", "SmallPT")],
                [p("main.py", "SmallPT"), p("Inicialização e preparação do schema.", "SmallPT")],
                [p("gui.py", "SmallPT"), p("LoginWindow, AppGUI e MainWindow; telas Tkinter.", "SmallPT")],
                [p("database.py", "SmallPT"), p("DatabaseManager, consultas parametrizadas e regras transacionais.", "SmallPT")],
                [p("security.py", "SmallPT"), p("Hash e verificação de senha PBKDF2-HMAC-SHA256.", "SmallPT")],
                [p("logger.py", "SmallPT"), p("Registro de erros em error.log.", "SmallPT")],
                [p("create_admin.py", "SmallPT"), p("Criação interativa da conta administrativa inicial.", "SmallPT")],
                [p("schema.sql", "SmallPT"), p("Definição do banco, tabelas, índices e relacionamentos.", "SmallPT")],
                [p("tests/", "SmallPT"), p("Testes automatizados de validação e segurança.", "SmallPT")],
            ],
            colWidths=[38 * mm, 132 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]),
        ),
        p("3. Diagrama de classes (UML simplificado)", "Section"),
        UmlDiagram(),
        p(
            "AppGUI abre LoginWindow e, após autenticação, MainWindow. A janela "
            "principal chama DatabaseManager para clientes, discos e locações. "
            "Locacao referencia um Disco e um Cliente (um disco/cliente pode ter "
            "várias locações ao longo do tempo).",
            "SmallPT",
        ),
        PageBreak(),
        p("4. Dados e regras de negócio", "Section"),
        p("<b>usuarios:</b> credenciais administrativas; a senha em texto puro nunca "
          "é persistida. <b>discos:</b> título, artista, gênero, ano, código único e "
          "diária. <b>clientes:</b> nome, e-mail único, cadastro e eventual bloqueio. "
          "<b>locacoes:</b> referências ao disco/cliente, datas, valor, multa e status."),
        p("Regras implementadas", "Subsection"),
        p("• O prazo de cada locação é de cinco dias e o valor inicial equivale a cinco "
          "diárias.<br/>• Um disco só pode ter uma locação ativa por vez; cada cliente "
          "pode ter até três locações ativas.<br/>• Atrasos recebem status ATRASADO; "
          "na devolução, a multa é 50% da diária por dia de atraso.<br/>• Atraso acima "
          "de cinco dias bloqueia o cliente por 30 dias.<br/>• Chaves estrangeiras "
          "impedem apagar discos/clientes com locações; índices apoiam consultas."),
        p("5. Explicação do código", "Section"),
        p("<b>DatabaseManager:</b> abre e fecha conexão MySQL por operação, usa "
          "parâmetros SQL (%s), confirma transações de escrita e desfaz operações em "
          "caso de falha. Métodos CRUD cobrem discos e clientes; locações são criadas, "
          "consultadas, devolvidas e excluídas. O relatório agrega quantidade e receita "
          "por mês."),
        p("<b>AppGUI / MainWindow:</b> montam as janelas, formulários, tabelas "
          "Treeview, confirmação de exclusão, seletores e gráfico Matplotlib embutido. "
          "As falhas de MySQL são mostradas à pessoa usuária e registradas com stack "
          "trace no log."),
        p("<b>LoginWindow / security.py:</b> autenticação administrativa com PBKDF2 "
          "e salt aleatório; usuário não encontrado ou senha incorreta não concede "
          "acesso. As contas não são criadas com credencial padrão."),
        p("<b>CustomerAccessWindow / CustomerWindow:</b> login e cadastro de cliente, "
          "consulta do catálogo, reserva de discos disponíveis e acesso apenas ao "
          "histórico da própria conta."),
        p("<b>CoverArtService:</b> consulta o MusicBrainz pelo título/artista, obtém "
          "a imagem no Cover Art Archive, valida e grava o cache em desktop/covers/. "
          "A consulta roda em segundo plano e requer acesso à internet."),
        p("<b>Logger:</b> grava falhas técnicas em error.log no diretório desktop. "
          "O arquivo é aberto ao iniciar a aplicação e recebe entradas quando erros ocorrem."),
        p("6. Instalação e execução", "Section"),
        p("Execute os comandos abaixo a partir do diretório desktop/."),
        p("1. Execute <font name='Courier'>mysql -u root -p &lt; schema.sql</font> "
          "para criar o banco/tabelas.<br/>2. Crie e ative um ambiente virtual; instale "
          "as dependências com <font name='Courier'>python -m pip install -r "
          "requirements.txt</font>.<br/>3. Configure DB_HOST, DB_PORT, DB_NAME, DB_USER "
          "e DB_PASSWORD no ambiente.<br/>4. Execute "
          "<font name='Courier'>python create_admin.py</font> e depois "
          "<font name='Courier'>python main.py</font>.<br/>5. Rode os testes com "
          "<font name='Courier'>python -m unittest discover -s tests -v</font>."),
        p("A tela inicial oferece login administrativo e acesso do cliente. A "
          "navegação lateral abre a visão geral, o catálogo, clientes, locações "
          "e relatórios. Um "
          "cliente pode criar conta com e-mail não cadastrado e senha de pelo menos "
          "12 caracteres; depois pode consultar capas, reservar discos disponíveis "
          "e consultar somente o próprio histórico. Após login administrativo, "
          "a visão geral apresenta indicadores e atividade recente; as páginas "
          "Catálogo e Clientes permitem criar, selecionar/editar e excluir registros; "
          "Locações permite registrar empréstimos, devoluções e exclusões de histórico; "
          "Relatórios mostra os últimos seis meses."),
        p("7. Exemplos de uso", "Section"),
        Table(
            [
                [p("<b>Ação</b>", "SmallPT"), p("<b>Exemplo</b>", "SmallPT"), p("<b>Resultado</b>", "SmallPT")],
                [p("Cadastrar disco", "SmallPT"), p("Título: Clube da Esquina; código: CAT-001; diária: R$ 4,00.", "SmallPT"), p("Disco aparece no catálogo e no seletor de locação.", "SmallPT")],
                [p("Cadastrar cliente", "SmallPT"), p("Nome: Ana Souza; e-mail válido.", "SmallPT"), p("Cliente aparece na lista e no seletor.", "SmallPT")],
                [p("Registrar locação", "SmallPT"), p("Escolher disco e cliente e clicar em Registrar locação.", "SmallPT"), p("Prazo em cinco dias; valor de 5 diárias.", "SmallPT")],
                [p("Reservar disco", "SmallPT"), p("Entrar como cliente, selecionar disco disponível e confirmar.", "SmallPT"), p("Locação vinculada à conta; histórico visível somente ao cliente.", "SmallPT")],
                [p("Consultar capa", "SmallPT"), p("Selecionar o álbum no catálogo de cliente.", "SmallPT"), p("Busca MusicBrainz; imagem Cover Art Archive em cache local.", "SmallPT")],
                [p("Devolver", "SmallPT"), p("Selecionar locação ativa e confirmar devolução.", "SmallPT"), p("Status DEVOLVIDO; multa e eventual bloqueio calculados.", "SmallPT")],
                [p("Consultar relatório", "SmallPT"), p("Abrir Relatórios na navegação lateral.", "SmallPT"), p("Gráfico de locações e receita dos seis meses recentes.", "SmallPT")],
            ],
            colWidths=[34 * mm, 72 * mm, 64 * mm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]),
        ),
        Spacer(1, 5 * mm),
        p(
            "As figuras abaixo são capturas da interface Tkinter com registros "
            "demonstrativos; não acessam nem alteram o MySQL."
            if (DOCS / "tela_login.png").exists() and (DOCS / "tela_principal.png").exists()
            else "As figuras abaixo são esboços vetoriais das janelas Tkinter. "
            "Para incluir capturas reais com registros demonstrativos, execute "
            "<font name='Courier'>python -m desktop.capture_screenshots</font> "
            "em uma sessão gráfica que permita captura de tela.",
            "SmallPT",
        ),
        PageBreak(),
        p("8. Acesso do cliente e capas", "Section"),
        p("O cliente entra ou cria sua conta para consultar o catálogo, ver a "
          "disponibilidade e reservar. Capas são consultadas no MusicBrainz e no "
          "Cover Art Archive; nem todo álbum possui imagem cadastrada. A arte "
          "ilustrativa nas capturas do catálogo serve apenas para demonstrar a área "
          "de imagem; no uso normal a aplicação tenta obter a capa correspondente."),
        screen_image("tela_cliente_acesso.png", 65 * mm, False),
        screen_image("tela_cliente.png", 166 * mm, True),
        p("Figura 1 — Acesso do cliente e catálogo com capas e reserva."),
        PageBreak(),
        p("9. Capturas das telas administrativas", "Section"),
        p("As janelas abaixo mostram a administração do catálogo e do histórico."),
        screen_image("tela_login.png", 62 * mm, False),
        p(
            "Figura 2 — Login administrativo."
            if (DOCS / "tela_login.png").exists()
            else "Figura 1 — Esboço da janela de login.",
            "SmallPT",
        ),
        Spacer(1, 3 * mm),
        screen_image("tela_principal.png", 166 * mm, True),
        p(
            "Figura 3 — Cadastro de discos."
            if (DOCS / "tela_principal.png").exists()
            else "Figura 2 — Esboço da janela principal.",
            "SmallPT",
        ),
        PageBreak(),
        p("10. Locação e devolução", "Section"),
        p("A página Locações lista o histórico, registra novos empréstimos e permite "
          "devolver ou excluir o registro selecionado."),
        screen_image("tela_locacoes.png", 166 * mm, True),
        p(
            "Figura 4 — Cadastro e histórico de locações."
            if (DOCS / "tela_locacoes.png").exists()
            else "Figura 3 — Esboço da tela de locações.",
            "SmallPT",
        ),
        PageBreak(),
        p("11. Relatório gráfico", "Section"),
        p("A página Relatórios combina a quantidade mensal de locações e a receita "
          "registrada no período recente."),
        screen_image("tela_relatorio.png", 166 * mm, True, report_window=True),
        p(
            "Figura 5 — Relatório Matplotlib capturado."
            if (DOCS / "tela_relatorio.png").exists()
            else "Figura 4 — Esboço do relatório mensal.",
            "SmallPT",
        ),
        p("12. Segurança e limitações", "Section"),
        p("Use usuário MySQL dedicado e senha forte via variáveis de ambiente. "
          "A conta administrativa usa PBKDF2 e não existe senha padrão. A aplicação "
          "desktop foi concebida para uso administrativo local; controle o acesso ao "
          "computador e não exponha as credenciais do MySQL. Os testes incluídos são "
          "unitários; uma validação integrada exige servidor MySQL ativo."),
    ]
    document.build(story, onFirstPage=footer, onLaterPages=footer)


def make_presentation() -> None:
    output = DOCS / "apresentacao.pdf"
    page_width, page_height = landscape(A4)
    document = SimpleDocTemplate(
        str(output), pagesize=(page_width, page_height), rightMargin=24 * mm,
        leftMargin=24 * mm, topMargin=20 * mm, bottomMargin=18 * mm,
        title="Apresentação Groove Desktop",
    )
    slides = [
        ("Groove Desktop", ["Locadora de discos em Python", "Tkinter · MySQL · Matplotlib", "Apresentação sugerida: 20 minutos"], 1),
        ("Problema e objetivo", ["Organizar um catálogo e o histórico de empréstimos.", "Reduzir erros em cadastro, disponibilidade e devolução.", "Visualizar a atividade da locadora por período."], 2),
        ("Tecnologias", ["Python 3.10+ e Tkinter: interface desktop.", "MySQL: persistência relacional e integridade referencial.", "Matplotlib: relatório gráfico; PBKDF2: proteção das senhas."], 2),
        ("Arquitetura e POO", ["AppGUI coordena as janelas de login e administração.", "MainWindow organiza discos, clientes, locações e relatório.", "DatabaseManager encapsula SQL, conexões e transações."], 2),
        ("Modelo de dados", ["usuarios: credenciais administrativas com hash.", "discos e clientes: entidades cadastrais.", "locacoes: relacionamento, datas, valores, multa e situação."], 2),
        ("Demonstração: acesso e cadastros", ["Criar a conta administrativa pelo script seguro.", "Autenticar na janela de login.", "Cadastrar, selecionar/editar e excluir disco ou cliente."], 3),
        ("Demonstração: reservas e capas", ["Criar conta ou entrar como cliente.", "Consultar capas do MusicBrainz e Cover Art Archive.", "Reservar disco disponível e conferir o histórico pessoal."], 3),
        ("Relatório e observabilidade", ["Gráfico mensal: quantidade de locações e receita.", "Erros de MySQL são informados na interface.", "Falhas técnicas e contexto ficam em desktop/error.log."], 2),
        ("Qualidade e segurança", ["SQL parametrizado e transações para operações de escrita.", "Senha administrativa com PBKDF2-HMAC-SHA256 e salt único.", "Testes unitários de hash e validação; integração requer MySQL."], 2),
        ("Execução", ["Criar banco: mysql -u root -p < schema.sql.", "Instalar: python -m pip install -r requirements.txt.", "Configurar DB_*; python create_admin.py; python main.py."], 1),
        ("Conclusão e perguntas", ["CRUD, autenticação, regras de locação e relatório integrados.", "Próximos passos: ampliar testes automatizados e filtros de relatórios.", "Perguntas?"], 0),
    ]
    story: list[Flowable] = []
    for index, (title, bullets, minutes) in enumerate(slides):
        if index:
            story.append(PageBreak())
        story.append(Spacer(1, 10 * mm))
        story.append(p(escape(title), "SlideTitle"))
        if index == 0:
            story.append(Spacer(1, 16 * mm))
            story.append(p(escape(bullets[0]), "CoverSub"))
            story.append(Spacer(1, 8 * mm))
        screenshot_config = {
            5: ("tela_cliente_acesso.png", 70 * mm, False, False, 179 * mm),
            6: ("tela_cliente.png", 135 * mm, True, False, 114 * mm),
            7: ("tela_relatorio.png", 135 * mm, True, True, 114 * mm),
        }
        if index in screenshot_config:
            filename, image_width, main_window, report_window, text_width = (
                screenshot_config[index]
            )
            bullet_text = "<br/><br/>".join(
                "•  " + escape(bullet) for bullet in bullets
            )
            image = screen_image(filename, image_width, main_window, report_window)
            story.append(
                Table(
                    [[p(bullet_text, "SlideBody"), image]],
                    colWidths=[text_width, 249 * mm - text_width],
                    style=TableStyle([
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ]),
                )
            )
        else:
            for bullet in bullets:
                story.append(p("•  " + escape(bullet), "SlideBody"))
        story.append(Spacer(1, 8 * mm))
        story.append(p(f"Roteiro sugerido · {minutes} min", "SmallPT"))
        story.append(Spacer(1, 10 * mm))
        story.append(p(f"GROOVE  /  {index + 1:02d}", "SmallPT"))
    document.build(story)


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    make_documentation()
    make_presentation()
    print(f"PDFs gerados em {DOCS}")


if __name__ == "__main__":
    main()
