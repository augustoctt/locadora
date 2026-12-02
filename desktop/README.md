# Groove Desktop — Locadora de discos

Aplicação desktop em Python/Tkinter para administrar uma locadora de discos e atender clientes. A interface tem navegação lateral, painel-resumo, cadastros, locações e relatórios gráficos.

## Requisitos

- Python 3.10 ou superior, com Tk/Tkinter instalado
- MySQL Server 8.0 ou superior
- Dependências Python listadas em `requirements.txt`

## Instalação e configuração

Execute os comandos a partir da raiz deste repositório.

1. Crie o banco e as tabelas (ou conceda ao usuário da aplicação permissão para criar tabelas):

   ```bash
   mysql -u root -p < desktop/schema.sql
   ```

2. Crie um ambiente virtual e instale as dependências:

   ```bash
   python3 -m venv desktop/.venv
   source desktop/.venv/bin/activate
   python -m pip install -r desktop/requirements.txt
   ```

   No Windows, ative o ambiente com `desktop\.venv\Scripts\activate`.

3. Configure a conexão MySQL por variáveis de ambiente. A senha nunca deve ser gravada no código:

   ```bash
   export DB_HOST=127.0.0.1
   export DB_PORT=3306
   export DB_NAME=locadora_discos
   export DB_USER=root
   export DB_PASSWORD='sua-senha-do-mysql'
   ```

   Os valores padrão são `127.0.0.1:3306`, banco `locadora_discos`, usuário `root` e senha vazia. Em ambientes reais, use uma conta MySQL própria com privilégios mínimos.

4. Crie o primeiro usuário administrativo e inicie a aplicação:

   ```bash
   python -m desktop.create_admin
   python -m desktop.main
   ```

   A senha administrativa precisa ter pelo menos 12 caracteres. Ela é armazenada como hash PBKDF2-HMAC-SHA256 com salt aleatório; não existe conta ou senha padrão.

## Funcionalidades

- Login administrativo e janela principal em janelas Tkinter separadas.
- Área independente para clientes: cadastro/login com senha protegida por PBKDF2, consulta do catálogo, reserva de discos disponíveis e histórico pessoal de locações.
- Busca automática de capas por título/artista no MusicBrainz e Cover Art Archive; imagens verificadas são armazenadas em `desktop/covers/` e associadas ao disco.
- CRUD completo de discos e clientes.
- Registro, consulta, devolução e exclusão de locações.
- Regras de negócio: prazo de cinco dias, até três locações ativas por cliente, disco indisponível enquanto emprestado, multa de 50% da diária por dia de atraso e bloqueio de 30 dias após mais de cinco dias de atraso.
- Gráfico dos últimos seis meses, com quantidade de locações e receita.
- Na tela inicial, **Abrir área do cliente** dá acesso ao catálogo, às capas e às reservas.
- Falhas de banco são apresentadas na interface e registradas em `error.log`.
- Consultas SQL parametrizadas e transações para operações de escrita.

### Fluxo do cliente

1. Abra **Área do cliente** na tela inicial.
2. Entre com e-mail/senha ou crie uma conta nessa janela.
3. Na navegação lateral, abra **Catálogo**, selecione um disco disponível e escolha **Reservar disco**. A reserva cria uma locação de cinco dias sujeita às mesmas regras de disponibilidade, limite e bloqueio.
4. Abra **Minhas locações** para consultar somente o histórico da conta autenticada.
5. Ao selecionar um álbum, a aplicação consulta o MusicBrainz e o Cover Art Archive em segundo plano; capas ficam em cache local. A consulta depende de acesso à internet e pode não encontrar arte para todos os discos.

Clientes sem senha, inclusive cadastros administrativos antigos, podem ter uma senha inicial definida ou redefinida pelo administrador ao editar o cadastro. O campo de senha é opcional; deixá-lo vazio preserva a senha atual. O cliente também pode criar uma conta pela tela de acesso se o e-mail ainda não estiver cadastrado. Não existe senha administrativa padrão nem recuperação automática de senha.

Na primeira inicialização com um schema MySQL antigo, o usuário de banco precisa das permissões `ALTER` em `clientes` e `discos` para adicionar hash de senha e caminho de capa. A migração é executada uma única vez de forma idempotente.

## Testes

```bash
python -m unittest discover -s desktop/tests -t . -v
```

Os testes cobrem hash de senhas e validações locais. Para verificar as operações integradas, configure um MySQL de teste, inicie a aplicação e exercite os fluxos de cadastro, edição, exclusão, locação, devolução e relatório.

## Documentação e apresentação

Os PDFs entregáveis estão em `desktop/docs/documentacao.pdf` e `desktop/docs/apresentacao.pdf`. Para regenerá-los após alterar os materiais:

```bash
python -m desktop.capture_screenshots
python -m desktop.gerar_pdfs
```

`capture_screenshots` abre as telas Tkinter reais com registros demonstrativos e salva as imagens usadas nos PDFs. Execute em uma sessão gráfica; não conecta ao banco real.
