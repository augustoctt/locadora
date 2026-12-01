# Groove — Locadora de Discos

Aplicação web e API REST para administrar um catálogo de discos, clientes e locações. Construída com Java 25, Spring Boot 3, Spring Security, Spring Data JPA e H2.

## Funcionalidades

- Painel administrativo com indicadores de catálogo, clientes e locações.
- Cadastro, edição, busca e exclusão de discos e clientes.
- Filtros de catálogo por gênero e disponibilidade; busca por título, artista ou código.
- Biblioteca de discos com filtros, detalhes do álbum e reserva pelo cliente autenticado.
- Filtros de locações por cliente/disco e status, com histórico de prazos, devoluções e valores.
- Senhas de clientes armazenadas com BCrypt e autorização por perfil na API.
- Capas e faixas consultadas no MusicBrainz e Cover Art Archive; capas também podem ser servidas localmente.

## Requisitos

- JDK 25 ou superior
- Maven 3.9 ou superior

## Configuração e execução

Configure uma senha administrativa forte, com pelo menos 12 caracteres, antes de iniciar. Sem essa configuração, o servidor inicia sem uma conta administrativa disponível.

Linux/macOS:

```bash
export GROOVE_ADMIN_USERNAME=admin
export GROOVE_ADMIN_PASSWORD='use-uma-senha-forte-com-pelo-menos-12-caracteres'
mvn spring-boot:run
```

PowerShell:

```powershell
$env:GROOVE_ADMIN_USERNAME = "admin"
$env:GROOVE_ADMIN_PASSWORD = "use-uma-senha-forte-com-pelo-menos-12-caracteres"
mvn spring-boot:run
```

A aplicação fica em http://localhost:8080. O H2 em memória e os dados de exemplo são configurados em `src/main/resources/application.properties`; o banco é recriado ao reiniciar.

### Primeiros passos

1. Entre na interface usando o usuário e a senha administrativos definidos no ambiente.
2. Em **Clientes**, crie uma conta e defina uma senha com pelo menos 12 caracteres. Clientes de exemplo não têm senha; edite um cliente para habilitar o acesso.
3. O cliente entra com o e-mail e a senha cadastrados, consulta a biblioteca e registra locações para a própria conta.
4. A administração pode cadastrar discos, gerenciar clientes, consultar todas as locações e registrar devoluções.

O login cria uma sessão protegida por CSRF. As rotas de gestão exigem perfil administrativo; clientes só podem consultar o próprio histórico e criar locações em seu nome. Configure HTTPS antes de disponibilizar o sistema fora de um ambiente local.

## Regras de locação

- Um disco não pode ter mais de uma locação ativa.
- Cada cliente pode manter até três locações ativas e não pode alugar enquanto estiver bloqueado.
- O prazo é de cinco dias; o valor inicial é a diária multiplicada por cinco.
- Atrasos são atualizados para `ATRASADO` nas consultas e operações de locação.
- A multa é 50% da diária por dia de atraso. Mais de cinco dias de atraso bloqueiam o cliente por 30 dias.
- O preço da locação fica registrado, sem ser alterado quando a diária do disco muda.
- Não é possível excluir discos ou clientes com histórico de locações.

Os dados de demonstração incluem a locação 1, de Ana Souza, com prazo vencido há sete dias. Ao devolvê-la, a multa é calculada e a cliente fica bloqueada por 30 dias.

## API e permissões

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/auth/csrf` | Público | Obtém token CSRF para o login |
| POST | `/auth/login` | Público + CSRF | Autentica e inicia uma sessão |
| GET | `/auth/me` | Autenticado | Consulta a conta atual |
| POST | `/auth/logout` | Autenticado + CSRF | Encerra a sessão |
| GET | `/discos`, `/discos/{id}`, `/discos/busca?titulo={texto}` | Público | Consulta o catálogo |
| POST/PUT/DELETE | `/discos`, `/discos/{id}` | Administrador | Gerencia discos |
| GET/POST/PUT/DELETE | `/clientes`, `/clientes/{id}` | Administrador | Gerencia clientes e suas contas |
| GET | `/clientes/{id}/locacoes`, `/discos/{id}/locacoes` | Administrador | Consulta histórico por cliente ou disco |
| GET | `/locacoes`, `/locacoes/{id}` | Autenticado | Administrador vê todas; cliente vê apenas as próprias |
| POST | `/locacoes` | Autenticado | Administrador cria para um cliente; cliente cria para si |
| PATCH | `/locacoes/{id}/devolucao` | Administrador | Registra devolução |

O corpo para criar uma conta de cliente é `{"nome":"Ana Souza","email":"ana@example.com","senha":"uma-senha-com-12-caracteres"}`. A senha é opcional ao criar clientes sem acesso; ao atualizar, omiti-la mantém a senha atual.

Para usar a API via `curl`, obtenha o token CSRF, envie as credenciais e mantenha o cookie de sessão:

```bash
curl -c cookies.txt -b cookies.txt http://localhost:8080/auth/csrf
# Copie o valor "token" da resposta abaixo para CSRF_TOKEN.
export CSRF_TOKEN='token-retornado-pela-api'
curl -c cookies.txt -b cookies.txt \
  -H 'Content-Type: application/json' \
  -H "X-XSRF-TOKEN: $CSRF_TOKEN" \
  -d "{\"usuario\":\"$GROOVE_ADMIN_USERNAME\",\"senha\":\"$GROOVE_ADMIN_PASSWORD\"}" \
  http://localhost:8080/auth/login
# Após autenticar, obtenha o novo token CSRF para operações que alteram dados.
curl -c cookies.txt -b cookies.txt http://localhost:8080/auth/csrf
export CSRF_TOKEN='novo-token-retornado-pela-api'
curl -c cookies.txt -b cookies.txt \
  -H "X-XSRF-TOKEN: $CSRF_TOKEN" \
  http://localhost:8080/clientes
```

As respostas de validação usam HTTP 400; recursos inexistentes retornam 404, regras de negócio violadas retornam 409 e acessos sem permissão retornam 401 ou 403. O arquivo `requests.http` contém exemplos de requisições; para operações protegidas, mantenha o cookie de sessão e envie o token CSRF obtido em `/auth/csrf`.

## Testes

```bash
mvn test
```

## Estrutura

```text
src/main/java/com/locadoradiscos/
├── config/       # Segurança, capas e carga de demonstração
├── controller/   # Endpoints REST e autenticação
├── dto/          # Contratos de entrada e saída
├── entity/       # Disco, Cliente e Locacao
├── exception/    # Erros HTTP da API
├── repository/   # Repositórios Spring Data JPA
└── service/      # Regras de negócio
src/main/resources/static/  # Interface web
```
