# 🎵 Locadora de Discos — API REST

API RESTful em **Spring Boot 3 / Java 25** para gerenciar uma locadora de discos: catálogo, clientes e locações.

## Integrantes
- Nome do integrante 1
- Nome do integrante 2
- Nome do integrante 3

## Tema escolhido
Uma locadora que empresta discos (vinil/CD) a clientes cadastrados por um prazo fixo. O sistema controla o catálogo,
quem pode alugar, quais discos estão disponíveis e cobra multa por atraso.

| Papel | Entidade | Campos principais |
|---|---|---|
| Entidade Base 1 | `Disco` | titulo, artista, genero, anoLancamento, **codigoCatalogo (único e automático)**, valorDiaria |
| Entidade Base 2 | `Cliente` | nome, **email (único)**, dataCadastro (automática), bloqueadoAte |
| Entidade Central | `Locacao` | disco, cliente, dataLocacao, dataDevolucaoPrevista, dataDevolucaoEfetiva, valorLocacao, valorMulta, status (`EM_ANDAMENTO`, `ATRASADO`, `DEVOLVIDO`) |

Relacionamentos: `Disco 1 ↔ N Locacao` e `Cliente 1 ↔ N Locacao` (`@ManyToOne` em `Locacao`, `@OneToMany(mappedBy)` nas bases).

## Regras de negócio (todas na camada `@Service` — `LocacaoService`)

**RN1 – Disponibilidade.** Um disco só pode ser locado se não houver locação `EM_ANDAMENTO` ou `ATRASADO` para ele.

**RN2 – Limite.** Cada cliente pode ter no máximo **3 locações ativas** (`EM_ANDAMENTO` ou `ATRASADO`).

**RN3 – Cálculos automáticos.** O JSON da locação traz só `discoId` e `clienteId`. O backend define:
`dataLocacao = hoje`, `dataDevolucaoPrevista = hoje + 5 dias` e `valorLocacao = valorDiaria × 5` (o valor é gravado na locação,
então mudar o preço do disco depois não altera locações antigas).

**RN4 – Penalidades.** Ao devolver após a data prevista:
- multa = **50% da diária × dias de atraso** (`valorMulta`);
- se o atraso for **maior que 5 dias**, o cliente fica **bloqueado por 30 dias** (`bloqueadoAte`) e não consegue novas locações nesse período.

> Locações em andamento cujo prazo venceu passam automaticamente para `ATRASADO` (verificado a cada registro/consulta de locações).
> Ao devolver, o status final é sempre `DEVOLVIDO`; a multa fica registrada em `valorMulta`.

Outras regras: e-mail do cliente e código de catálogo do disco são únicos; não é possível excluir disco ou cliente que
possua locações vinculadas.

## Como executar
Pré-requisitos: **JDK 25+** e **Maven 3.9+**.

```bash
mvn spring-boot:run
```

- API: http://localhost:8080
- Console H2: http://localhost:8080/h2-console — JDBC URL `jdbc:h2:mem:locadoradb`, usuário `sa`, senha vazia
- Por padrão o sistema sobe com dados de exemplo (`app.seed.enabled=true` em `application.properties`).

### Cenário de demonstração
Com a carga inicial, a **locação 1** (Ana, "Clube da Esquina") está 7 dias atrasada:
1. `GET /locacoes` → a locação 1 aparece como `ATRASADO`.
2. `PATCH /locacoes/1/devolucao` → multa de `8.00 × 0.5 × 7 = 28.00` e Ana bloqueada por 30 dias.
3. `POST /locacoes` com `clienteId: 1` → **409** (cliente bloqueado).
4. `POST /locacoes` com `discoId: 2` → **409** (disco já locado, RN1).

O arquivo `requests.http` tem todas as requisições prontas (IntelliJ HTTP Client / VS Code REST Client).

## Endpoints

| Verbo | Rota | Ação | Sucesso |
|---|---|---|---|
| POST | `/discos` | Cadastrar disco (código de catálogo gerado automaticamente) | 201 |
| GET | `/discos` | Listar discos | 200 |
| GET | `/discos/{id}` | Buscar por id | 200 |
| GET | `/discos/busca?titulo={texto}` | Buscar por título (query method) | 200 |
| PUT | `/discos/{id}` | Atualizar disco | 200 |
| DELETE | `/discos/{id}` | Excluir disco | 204 |
| GET | `/discos/{id}/locacoes` | Locações de um disco | 200 |
| POST | `/clientes` | Cadastrar cliente | 201 |
| GET | `/clientes` | Listar clientes | 200 |
| GET | `/clientes/{id}` | Buscar por id | 200 |
| PUT | `/clientes/{id}` | Atualizar cliente | 200 |
| DELETE | `/clientes/{id}` | Excluir cliente | 204 |
| GET | `/clientes/{id}/locacoes` | Locações de um cliente | 200 |
| POST | `/locacoes` | Registrar locação (`{"discoId":1,"clienteId":1}`) | 201 |
| GET | `/locacoes` | Listar locações | 200 |
| GET | `/locacoes/{id}` | Buscar locação por id | 200 |
| PATCH | `/locacoes/{id}/devolucao` | Registrar devolução | 200 |

### Códigos de erro
| Status | Quando |
|---|---|
| 400 | Validação dos DTOs (`@NotBlank`, `@Email`...), JSON malformado, parâmetro inválido |
| 404 | Recurso inexistente |
| 409 | Regra de negócio violada, valor duplicado, exclusão de registro em uso |

Exemplo de erro de validação (`POST /clientes` com e-mail inválido):
```json
{
  "timestamp": "2026-11-04T10:15:30.123",
  "status": 400,
  "erro": "Bad Request",
  "mensagem": "Dados de entrada inválidos",
  "caminho": "/clientes",
  "campos": { "email": "E-mail em formato inválido" }
}
```

## Estrutura
```
com.locadoradiscos
├── controller   (DiscoController, ClienteController, LocacaoController)
├── service      (DiscoService, ClienteService, LocacaoService ← regras RN1–RN4)
├── repository   (Spring Data JPA + query methods)
├── entity       (Disco, Cliente, Locacao, StatusLocacao)
├── dto          (records de entrada/saída + ErroResponse)
├── exception    (exceções + GlobalExceptionHandler @RestControllerAdvice)
└── config       (DataLoader — carga inicial opcional)
```
# locadora
