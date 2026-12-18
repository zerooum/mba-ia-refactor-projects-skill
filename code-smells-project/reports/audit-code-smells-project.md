```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3 + Flask 3.1.1 (flask-cors 5.0.1, sqlite3 driver cru)
Files:   4 analyzed | 780 lines of code
Routes:  19 endpoints
Date:    2026-12-18
================================
```

## Summary

| Severidade | Findings |
|---|---|
| CRITICAL | 6 |
| HIGH | 7 |
| MEDIUM | 4 |
| LOW | 2 |
| **Total** | **19** |

Nível de organização: **Nível 1 — monolito flat.** `app.py`, `controllers.py`, `models.py` e `database.py` soltos na
raiz; `app.py` registra rotas **e** executa SQL (`app.py:49-55`, `app.py:66-69`); `models.py` mistura SQL,
serialização e regra de negócio de 4 domínios; `database.py` faz conexão, DDL e seed.

## Findings

### [CRITICAL] SQL Injection por concatenação (AP-02)

- **File:** `models.py:109-111`
- **Occurrences:** 22
  - `models.py:109-111` — `login_usuario`: `email` e `senha` do body concatenados no `WHERE`
  - `models.py:47-50` — `criar_produto`: `nome`, `descricao`, `categoria` do body
  - `models.py:57-61` — `atualizar_produto`: idem
  - `models.py:126-129` — `criar_usuario`: `nome`, `email`, `senha` do body
  - `models.py:289-299` — `buscar_produtos`: `termo` (4 fragmentos: `:291`, `:293`, `:295`, `:297`) e `categoria` da query string
  - `models.py:140` — `criar_pedido`: `item["produto_id"]` do body (não tipado)
  - `models.py:148-151` — `criar_pedido`: `usuario_id` do body no `INSERT INTO pedidos`
  - `models.py:155` — `criar_pedido`: `produto_id` do body
  - `models.py:157-161` — `criar_pedido`: `produto_id`, `quantidade` do body no `INSERT INTO itens_pedido`
  - `models.py:163-166` — `criar_pedido`: `quantidade`, `produto_id` do body no `UPDATE produtos`
  - `models.py:279-281` — `atualizar_status_pedido`
  - `models.py:28`, `models.py:68`, `models.py:92`, `models.py:174`, `models.py:188`, `models.py:192`, `models.py:220`, `models.py:224` — ids concatenados (path param `int`, mas mesmo padrão inseguro)
- **Description:** Toda query de runtime é montada com `+`. Nenhuma usa placeholder, embora o seed
  (`database.py:70-73`, `:80-83`) já use `?`.
- **Impact:** **Verificado em execução.** `POST /login` com
  `{"email":"admin@loja.com' OR '1'='1' --","senha":"x"}` retornou HTTP 200 e autenticou como `Admin`
  (`tipo: admin`) sem senha. `GET /produtos/busca?q=...` e `POST /produtos` permitem ler/alterar qualquer tabela.
- **Recommendation:** Trocar **todas** as 22 montagens por queries parametrizadas (`?`) dentro de repositórios
  (`src/models/*_repository.py`); `buscar_produtos` monta só a lista de cláusulas fixas e passa os valores
  em `params`. Nenhum `execute` com `+`/f-string em `src/`. (T-02)

### [CRITICAL] Endpoint sensível sem autenticação ou autorização (AP-05)

- **File:** `app.py:59-78`
- **Occurrences:** 14 rotas sem guard (zero guards no projeto; `/login` não emite credencial)
  - `app.py:59-78` — `POST /admin/query`: executa SQL arbitrário vindo do body (`cursor.execute(query)` em `app.py:69`)
  - `app.py:47-57` — `POST /admin/reset-db`: apaga as 4 tabelas
  - `app.py:14`, `app.py:15`, `app.py:16` — `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`
  - `app.py:18` — `GET /usuarios` (lista todos com senha)
  - `app.py:19` — `GET /usuarios/<id>` (IDOR: qualquer id)
  - `app.py:23` — `POST /pedidos` (cria pedido em nome de qualquer `usuario_id`)
  - `app.py:24` — `GET /pedidos` (todos os pedidos)
  - `app.py:25` — `GET /pedidos/usuario/<usuario_id>` (IDOR)
  - `app.py:26` — `PUT /pedidos/<id>/status`
  - `app.py:28` — `GET /relatorios/vendas` (faturamento)
  - `controllers.py:167-186` — `POST /login` só devolve o usuário, sem token: não há credencial para exigir
- **Description:** Nenhuma rota verifica identidade. A única "autenticação" é `login`, que não emite nada.
- **Impact:** Qualquer cliente anônimo zera o banco (`POST /admin/reset-db`), executa `DROP TABLE` ou lê
  `usuarios` inteira via `POST /admin/query`, altera preço/estoque e status de pedidos, e lê dados pessoais de
  todos os usuários.
- **Recommendation:** `/login` passa a emitir token assinado (chave nova `token` na resposta, aditiva) e cada rota
  recebe o guard da sua classe (T-16):

| Rota | Classe |
|---|---|
| `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` | pública |
| `POST /pedidos` | autenticado, e `usuario_id` do body = próprio usuário ou admin (dono-ou-admin) |
| `GET /usuarios/<id>`, `GET /pedidos/usuario/<usuario_id>` | dono-ou-admin |
| `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db` | admin |
| `POST /admin/query` | **remover** (guard não resolve execução arbitrária — BC-2) |

  Anônimo → 401; autenticado sem permissão → 403. (T-16)

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)

- **File:** `app.py:7`
- **Occurrences:** 6
  - `app.py:7` — `SECRET_KEY` literal
  - `controllers.py:289` — a mesma `SECRET_KEY` repetida literal na resposta do `/health`
  - `app.py:8` — `DEBUG = True` literal
  - `app.py:88` — `app.run(host="0.0.0.0", port=5000, debug=True)`: debugger Werkzeug exposto na rede
  - `database.py:76-78` — senhas do seed (`admin` e 2 clientes) literais
  - `database.py:5` — caminho do banco literal, relativo ao CWD
- **Description:** Toda configuração é literal no código; nenhuma leitura de ambiente.
- **Impact:** Quem lê o repositório forja sessão/token com a `SECRET_KEY` e conhece a senha do admin.
  `debug=True` + `0.0.0.0` expõe o console interativo do Werkzeug (execução de código) a qualquer host da rede.
  A chave está no histórico do git: precisa ser **rotacionada**, não só movida.
- **Recommendation:** `src/config/settings.py` lê `SECRET_KEY` (obrigatória, nova), `DEBUG` (default off),
  `HOST` (default `127.0.0.1`), `PORT`, `DB_PATH` (default `loja.db` resolvido a partir da raiz do projeto) e
  `SEED_ADMIN_PASSWORD`/`SEED_CLIENT_PASSWORD` do ambiente (`.env` via `python-dotenv`); `.env.example` com
  `CHANGE_ME`; `.env` no `.gitignore`; `/health` deixa de ecoar a chave (BC-4). (T-01)

### [CRITICAL] Dado sensível vazado na resposta (AP-06)

- **File:** `controllers.py:286-289`
- **Occurrences:** 21
  - `controllers.py:289` — `/health` devolve `"secret_key"`
  - `controllers.py:287` — `/health` devolve `"db_path"` (caminho interno)
  - `models.py:83` — `get_todos_usuarios` serializa `"senha"` → `GET /usuarios`
  - `models.py:99` — `get_usuario_por_id` serializa `"senha"` → `GET /usuarios/<id>`
  - `controllers.py:12`, `:22`, `:62`, `:96`, `:109`, `:126`, `:134`, `:144`, `:165`, `:186`, `:220`, `:227`, `:235`, `:255`, `:262`, `:292` e `app.py:78` — `jsonify({"erro": str(e)})` (17x)
- **Description:** Respostas HTTP carregam segredo, senha e mensagem interna de exceção.
- **Impact:** **Verificado em execução.** `GET /health` devolveu a `SECRET_KEY`; `GET /usuarios/1` devolveu
  `"senha":"admin123"`; `POST /produtos` com `"preco":"dez"` devolveu `"'<' not supported between instances of
  'str' and 'int'"`; `GET /produtos/busca?q=%' UNION...` devolveu o erro do parser SQL (ajuda a calibrar injection).
- **Recommendation:** Serializer de usuário sem `senha` (BC-3); `/health` sem `secret_key` e `db_path` (BC-4);
  handler central (`@app.errorhandler(Exception)`) que loga a exceção e responde `{"erro": "Erro interno do
  servidor"}` com 500 — mesma chave, sem `str(e)`. (T-07 + T-10)

### [CRITICAL] Senha em texto puro (AP-04)

- **File:** `models.py:109-111`
- **Occurrences:** 3
  - `models.py:126-129` — `criar_usuario` grava `senha` como veio
  - `database.py:75-83` — seed grava senhas em texto puro
  - `models.py:109-111` — login compara senha em texto puro dentro do SQL (`senha = '...'`)
- **Description:** Nenhum hash em lugar nenhum; a senha é dado comum na tabela `usuarios`.
- **Impact:** Qualquer leitura do banco (ou de `GET /usuarios`, ou de `POST /admin/query`) entrega a senha
  de todos os usuários, reutilizável em outros serviços.
- **Recommendation:** (1) hash com `werkzeug.security.generate_password_hash` no cadastro e no seed;
  (2) login busca por email (parametrizado) e verifica com `check_password_hash`; (3) **migração no boot**: toda
  linha de `usuarios.senha` fora do formato de hash (`scrypt:`/`pbkdf2:`) é re-hasheada a partir do texto puro
  existente — idempotente (hash não é re-hasheado). Assim os usuários do banco legado continuam logando com a
  mesma senha. (T-10 → Senhas legadas)

### [CRITICAL] God File (AP-03)

- **File:** `models.py:1-314`
- **Occurrences:** 4
  - `models.py:1-314` — SQL + serialização + regra de negócio (estoque/total `:138-146`, desconto `:256-262`) de 4 domínios (produto, usuário, pedido, relatório)
  - `controllers.py:1-292` — handlers HTTP de 5 domínios + validação + notificação + SQL direto (`:266-274`)
  - `app.py:1-88` — config + registro de rotas + handlers admin com SQL + bootstrap
  - `database.py:1-86` — conexão global + DDL + seed
- **Description:** Não há fronteira de camada nem de domínio; cada arquivo faz o trabalho de 2–4 camadas.
- **Impact:** Qualquer mudança (ex.: trocar a regra de desconto) obriga a abrir o arquivo que também
  contém SQL e serialização de 3 outros domínios; nada é testável isoladamente.
- **Recommendation:** Quebrar em `src/` por camada e domínio: `config/`, `infra/` (conexão, schema, seed),
  `models/` (entidades + regras + repositórios por domínio), `controllers/` (orquestração), `views/`
  (blueprints + serializers + validators), `middlewares/` (auth, erro). (T-03)

### [HIGH] Validação ausente ou divergente (AP-16) — promovido de MEDIUM

- **File:** `controllers.py:195-201`
- **Occurrences:** 10
  - `controllers.py:195-201` + `models.py:138-146` — `quantidade` dos itens sem checagem de tipo/faixa: **verificado**, `quantidade:-5` criou pedido com `total: -29999.95` e **aumentou** o estoque de 10 para 15
  - `controllers.py:195-198` — `usuario_id` não verificado: **verificado**, pedido criado para `usuario_id: 999` inexistente
  - `models.py:140-146` — item sem `produto_id`/`quantidade` → `KeyError` → 500
  - `controllers.py:43-46`, `controllers.py:87-90` — `preco`/`estoque` sem checagem de tipo: string → `TypeError` → 500 (verificado)
  - `controllers.py:64-93` vs `controllers.py:24-58` — update não valida tamanho de `nome` nem `categoria` (create valida `:47-54`)
  - `controllers.py:153-158` — `email` sem validação de formato
  - `controllers.py:153-160` + `database.py:30` — email sem checagem de duplicidade e sem `UNIQUE`: **verificado**, segundo `joao@email.com` criado com id 4
  - `controllers.py:155-158` — senha sem política mínima (aceita `"1"`)
  - `controllers.py:118-121` — `float(preco_min)`/`float(preco_max)` sem `try` → 500
  - `controllers.py:237-245` — `PUT /pedidos/<id>/status` em pedido inexistente responde 200 "Status atualizado" (verificado); `controllers.py:169-170` login sem body → 500
- **Description:** Entrada usada sem checagem de presença, tipo e faixa; regras de create e update divergem.
- **Promoção:** atinge caminho de **pagamento** (total do pedido negativo, estoque inflado) e de
  **autenticação** (senha sem política, conta duplicada por email).
- **Impact:** Cliente gera pedido de valor negativo e infla o estoque; duas contas com o mesmo email tornam o
  login ambíguo (o `fetchone` pega a primeira); entrada malformada vira 500 em vez de 400.
- **Recommendation:** Validators em `src/views/validators.py` aplicados igual em create e update: números
  (`preco`, `estoque`, `quantidade`, `preco_min/max`) com tipo e faixa (`quantidade` inteiro ≥ 1), itens com
  `produto_id` e `quantidade`, `usuario_id` existente, email com formato, senha ≥ 8 caracteres no cadastro,
  email duplicado → 400, pedido inexistente → 404, body ausente → 400 (BC-5). Índice `UNIQUE` em
  `usuarios.email` criado por **migração no boot** sobre o banco existente; se o banco legado já tiver emails
  duplicados, o boot aborta listando-os (decisão do operador, não apagamos usuário). O snapshot legado não tem
  duplicados. (T-09 + T-10)

### [HIGH] Erro sem tratamento centralizado (AP-11)

- **File:** `controllers.py:10-12`
- **Occurrences:** 17
  - `controllers.py:10`, `:21`, `:60`, `:95`, `:108`, `:125`, `:133`, `:143`, `:164`, `:185`, `:218`, `:226`, `:234`, `:254`, `:261`, `:291` e `app.py:77` — `except Exception as e: return jsonify({"erro": str(e)}), 500` copiado
- **Description:** Mesmo bloco `try/except → 500` em todos os handlers, sem `@app.errorhandler`.
- **Impact:** Erro de validação, erro de banco e bug viram o mesmo 500 com mensagem interna; tratar diferente
  exige editar 17 lugares.
- **Recommendation:** Exceções de domínio (`ValidationError` → 400, `NotFoundError` → 404,
  `AuthError` → 401/403) + `@app.errorhandler` central em `src/middlewares/error_handler.py`; os 17 `try/except`
  somem. (T-07)

### [HIGH] Fluxo multi-escrita sem transação (AP-12)

- **File:** `models.py:133-169`
- **Occurrences:** 3
  - `models.py:148-168` — `criar_pedido`: `INSERT pedidos` + N `INSERT itens_pedido` + N `UPDATE produtos` sem transação explícita nem rollback
  - `models.py:138-146` + `models.py:163-166` — check-then-act: estoque lido e decrementado sem condição atômica (race → estoque negativo)
  - `app.py:51-55` — `reset-db` com 4 `DELETE` sem rollback em caso de falha
- **Description:** Escritas relacionadas soltas, numa conexão global compartilhada (AP-09).
- **Impact:** Exceção no meio de `criar_pedido` deixa `INSERT`s pendentes na conexão compartilhada, que são
  **gravados pelo `commit()` da próxima requisição de qualquer cliente** — pedido sem itens ou com estoque não
  baixado. Dois pedidos simultâneos do último item vendem 2.
- **Recommendation:** `criar_pedido` numa transação única (`with conn:` → commit/rollback), decremento atômico
  `UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?` checando `rowcount` (falha → rollback
  + 400 "Estoque insuficiente"); `reset-db` numa transação. (T-13)

### [HIGH] Estado global mutável (AP-09)

- **File:** `database.py:4-10`
- **Occurrences:** 2
  - `database.py:4`, `database.py:8` — `db_connection` global reatribuído
  - `database.py:10` — `check_same_thread=False`: uma conexão SQLite para todas as threads do servidor
- **Description:** Singleton de conexão compartilhado entre requisições concorrentes.
- **Impact:** Transações de requisições diferentes se misturam (ver AP-12); sob carga, `sqlite3.ProgrammingError`
  / estado intermediário visível entre requisições.
- **Recommendation:** Conexão por requisição em `flask.g`, fechada em `teardown_appcontext`; sem `global`
  e sem `check_same_thread=False`. (T-13 / T-06)

### [HIGH] Regra de negócio na rota / Fat Controller (AP-07)

- **File:** `controllers.py:24-62`
- **Occurrences:** 6
  - `controllers.py:24-62`, `controllers.py:64-96` — validação e regra de produto inteira no handler; lista `categorias_validas` literal em `:52`
  - `controllers.py:237-255` — lista de status válidos literal (`:242`) e efeitos de transição (`:247-250`) no handler
  - `controllers.py:208-210` — "notificação" (email/SMS/push) disparada no handler
  - `controllers.py:264-292` — handler de health monta contagens com SQL próprio
  - `models.py:256-262` — regra de desconto por faixa de faturamento enterrada na função de acesso a dados
  - `models.py:138-146` — regra de estoque/total do pedido misturada às queries
- **Description:** Decisões de domínio vivem no handler HTTP ou entrelaçadas com SQL.
- **Impact:** A regra de desconto e a de estoque só são testáveis com banco real e HTTP; categorias/status são
  reescritos em cada lugar que precisa.
- **Recommendation:** Regras para `src/models/` (`Produto.CATEGORIAS`, `Pedido.STATUS`, `Pedido.calcular_total`,
  `Relatorio.desconto_por_faturamento`), orquestração em `src/controllers/`, notificação em
  `src/infra/notificador.py` chamada pelo controller; handlers em `src/views/` só fazem
  parse → controller → serializer. (T-04)

### [HIGH] Camada pulada (AP-10)

- **File:** `app.py:47-78`
- **Occurrences:** 3
  - `app.py:49-55` — rota `reset-db` executa `DELETE` direto
  - `app.py:66-69` — rota `admin/query` executa SQL direto
  - `controllers.py:266-274` — `health_check` executa `SELECT COUNT(*)` direto
- **Description:** Camada de entrada falando com o banco sem passar por model/repositório.
- **Impact:** Schema vaza para a camada HTTP; mudar tabela exige caçar SQL em rotas.
- **Recommendation:** `SistemaRepository.contagens()` / `.resetar()` em `src/models/`, chamados por
  `src/controllers/sistema_controller.py`; `admin/query` removida (BC-2). (T-04, T-05)

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)

- **File:** `models.py:1`
- **Occurrences:** 4
  - `models.py:1`, `controllers.py:3`, `app.py:4` — `from database import get_db`: conexão global importada direto
  - `controllers.py:208-210`, `:247-250` — notificação inline (`print`) sem ponto de substituição
- **Description:** Cada módulo busca sua dependência no import global.
- **Impact:** Testar controller exige banco real em `loja.db` do CWD; trocar o canal de notificação exige
  editar o handler.
- **Recommendation:** Repositórios recebem a conexão no construtor; controllers recebem repositórios e notificador
  (factories em `src/infra/`); nenhum `from database import get_db` em models/controllers/views. (T-05)

### [MEDIUM] Duplicação de código (AP-17)

- **File:** `models.py:12-21`
- **Occurrences:** 5
  - `models.py:12-21`, `models.py:31-40`, `models.py:304-313` — serialização de produto copiada 3x
  - `models.py:79-86`, `models.py:95-102` — serialização de usuário 2x
  - `models.py:171-201` vs `models.py:203-233` — `get_pedidos_usuario` e `get_todos_pedidos` idênticas exceto pelo `WHERE`
  - `controllers.py:28-46` vs `controllers.py:72-90` — validação de produto copiada (e divergente, ver AP-16)
  - `controllers.py:285` e `app.py:36` — versão `"1.0.0"` em dois lugares
- **Description:** Mesmos blocos reescritos em cada função.
- **Impact:** Campo novo em produto exige 3 edições; já há divergência entre create e update.
- **Recommendation:** Um serializer por entidade em `src/views/serializers.py`, uma query de pedidos com filtro
  opcional, um validator de produto, constante `VERSAO`. (T-04, T-12)

### [MEDIUM] N+1 queries (AP-15)

- **File:** `models.py:171-201`
- **Occurrences:** 4
  - `models.py:171-201` — `GET /pedidos/usuario/<id>` = 1 + N (itens por pedido) + M (nome por item) queries
  - `models.py:203-233` — `GET /pedidos` = 1 + N + M
  - `models.py:235-254` — relatório: 5 queries de agregação onde 1 `GROUP BY` resolve
  - `models.py:155` — `criar_pedido` relê o preço de cada produto já lido em `:140`
- **Description:** Query dentro de laço.
- **Impact:** 100 pedidos de 3 itens = 401 queries por chamada de `GET /pedidos`.
- **Recommendation:** Um `SELECT ... FROM itens_pedido JOIN produtos ... WHERE pedido_id IN (...)` agrupado em
  memória; relatório com `SUM(CASE ...)` numa query; reaproveitar o preço lido. (T-08)

### [MEDIUM] Configuração ou middleware inseguro (AP-19)

- **File:** `app.py:9`
- **Occurrences:** 4
  - `app.py:9` — `CORS(app)` libera qualquer origem
  - `app.py:21` — `/login` sem rate limiting (força bruta)
  - `models.py:7`, `models.py:75`, `models.py:206` — `SELECT *` sem paginação em coleções que crescem
  - `controllers.py:269-274` — healthcheck faz `COUNT(*)` em 3 tabelas inteiras
- **Description:** Defaults permissivos de middleware e consultas ilimitadas.
- **Impact:** Qualquer site chama a API com o navegador da vítima; login sem limite de tentativas; listagem
  cresce sem teto.
- **Recommendation:** CORS com origens de `CORS_ORIGINS` (BC-6, opcional); rate limit em `/login` (BC-7,
  opcional); paginação `limit/offset` (BC-8, opcional). Health mantém as contagens (contrato) via repositório.
  (T-01, T-09)

### [MEDIUM] API deprecated em uso (AP-18)

- **File:** `controllers.py:8`
- **Occurrences:** 9
  - `controllers.py:8`, `:11`, `:57`, `:61`, `:106`, `:208`, `:219`, `:248`, `:250` — `"..." + str(x)` como estilo de formatação
- **Description:** Concatenação com `str()` no lugar de f-string (as concatenações de SQL são tratadas no AP-02).
- **Impact:** Ilegível e propenso a `TypeError` quando o operando não é string.
- **Recommendation:** f-strings (ou `logging` com `%s`) — some junto com o T-11 dos `print`. (T-11)

### [LOW] Ruído de legibilidade (AP-21)

- **File:** `controllers.py:8`
- **Occurrences:** 25
  - `print` como logging (19x): `app.py:56`, `:83-86`; `controllers.py:8`, `:11`, `:57`, `:61`, `:106`, `:161`, `:179`, `:182`, `:208-210`, `:219`, `:248`, `:250` — `:161`, `:179`, `:182` gravam email (dado pessoal) no stdout
  - imports não usados: `database.py:2` (`os`), `models.py:2` (`sqlite3`)
  - nomes `cursor2`/`cursor3`: `models.py:187`, `:191`, `:219`, `:223`
  - `id` sombreando builtin: `models.py:24`, `:54`, `:65`, `:89`; `controllers.py:14`, `:56`, `:64`, `:98`, `:136`, `:160`
  - redundância `if not itens or len(itens) == 0`: `controllers.py:200`
- **Recommendation:** `logging` no lugar de `print` (sem email), remover imports mortos, nomes descritivos. (T-11, T-12)

### [LOW] Magic numbers e magic strings (AP-20)

- **File:** `models.py:257-262`
- **Occurrences:** 4
  - `models.py:257-262` — faixas de desconto `10000/0.1`, `5000/0.05`, `1000/0.02` sem nome
  - `models.py:150`, `:247`, `:250`, `:253`, `controllers.py:242` — status `'pendente'`, `'aprovado'`, `'cancelado'` literais
  - `controllers.py:52` — categorias literais
  - `controllers.py:285`, `app.py:36` — versão `"1.0.0"`
- **Recommendation:** Constantes nomeadas em `src/models/constantes.py`. (T-12)

## APIs Deprecated

Checagens rodadas: tabela Python do catálogo (`datetime.utcnow`, `Model.query.get`, `before_first_request`,
`flask.Markup/escape`, `werkzeug.urls`, `imp`, `distutils`, `hashlib.md5/sha1`, `asyncio.get_event_loop`), boot
com `python -W error::DeprecationWarning app.py` (subiu sem warning) e `pip list --outdated`.

| Obsoleto | Ocorrências | Equivalente moderno |
|---|---|---|
| `"a" + str(b)` como estilo | `controllers.py:8` … `:250` (9x) + concatenações SQL do AP-02 | f-string / `logging` |
| `flask-cors 5.0.1` (desatualizado) | `requirements.txt:2` | `flask-cors 6.x` (major nova — não atualizado nesta refatoração) |

Nenhuma outra API deprecated encontrada.

## Breaking changes propostos

1. **BC-1 [obrigatório — fecha AP-05] — Autenticação por token.** `/login` passa a devolver `token`
   (chave nova, aditiva). Rotas não públicas da matriz do AP-05 exigem `Authorization: Bearer <token>`:
   anônimo `200/201/400/404 → 401`; usuário sem permissão `→ 403`. Rotas: `POST/PUT/DELETE /produtos*`,
   `GET /usuarios`, `GET /usuarios/<id>`, `POST /pedidos`, `GET /pedidos`, `GET /pedidos/usuario/<id>`,
   `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`.
2. **BC-2 [obrigatório — fecha AP-05/AP-02] — `POST /admin/query` removida.** `200 → 404`.
3. **BC-3 [obrigatório — fecha AP-06] — `senha` sai de `GET /usuarios` e `GET /usuarios/<id>`.** Status igual; chave removida.
4. **BC-4 [obrigatório — fecha AP-06/AP-01] — `secret_key` e `db_path` saem de `GET /health`.** Status igual; chaves removidas. `debug` passa a refletir a config (default `false`).
5. **BC-5 [obrigatório — fecha AP-16] — Entrada inválida passa a ser rejeitada.** `quantidade` ≤ 0/não inteira,
   item sem `produto_id`, `usuario_id` inexistente: `201 → 400`; email duplicado, email sem formato, senha < 8:
   `201 → 400`; `PUT /produtos/<id>` com nome fora de 2–200 ou categoria inválida: `200 → 400`; `preco`/`estoque`
   não numéricos e `preco_min/max` inválidos: `500 → 400`; `PUT /pedidos/<inexistente>/status`: `200 → 404`;
   `/login` sem body: `500 → 400`. Entrada válida: comportamento idêntico.
6. **BC-6 [opcional — AP-19] — CORS restrito** às origens de `CORS_ORIGINS` (navegador de outra origem passa a ser bloqueado).
7. **BC-7 [opcional — AP-19] — Rate limit em `/login`** (`429` após N tentativas/minuto; exige dependência nova `flask-limiter`).
8. **BC-8 [opcional — AP-19] — Paginação** `limit/offset` em `GET /produtos`, `/usuarios`, `/pedidos` com limite default (lista longa passa a vir truncada).

## Baseline de comportamento

31/31 requisições responderam (19/19 endpoints, 0 respostas 5xx). Excluídas do smoke: nenhuma —
`DELETE /produtos/11` e `POST /admin/reset-db` rodam por último. Banco legado salvo em
`.refactor-arch/db-legado/loja.db` antes do smoke.

```
================================
Total: 19 findings
================================
```

## Resultado da refatoração (Fase 3)

| Severidade | Resolvidos | Não resolvidos |
|---|---|---|
| CRITICAL | 6/6 | — |
| HIGH | 7/7 | — |
| MEDIUM | 4/4 | — (nota: `flask-cors` segue em 5.0.1; a major 6.x não foi avaliada nesta refatoração) |
| LOW | 2/2 | — |

Placar CRITICAL/HIGH impresso por `recommendations.sh`: 41/41 ações com prova, incluindo migração de senhas e
índice `UNIQUE` executados sobre cópia do banco legado (`.refactor-arch/db-legado/loja.db`).

Breaking changes aplicados: BC-1, BC-2, BC-3, BC-4, BC-5, BC-6, BC-7, BC-8. Recusados: nenhum.
Smoke anônimo: 19/19 casos de rotas protegidas (11 endpoints) → 401; as 11 respostas públicas iguais ao baseline.
Smoke autenticado (admin): 30/31 = baseline; a divergência é o BC-2 (`POST /admin/query` → 404).
Cliente comum: 403 em toda rota admin e em recurso de outro usuário (`ap05-auth.sh`).

Mudanças de comportamento intencionais além dos BCs: `PUT /produtos/<id>` passou a validar nome e categoria como
o create (BC-5); respostas de erro ganharam a chave `sucesso: false` (aditiva); 500 responde mensagem genérica.
O segredo `SECRET_KEY` antigo e a senha do admin do seed estão no histórico do git: **rotacione-os**.

Itens mortos (AP-14): sem finding AP-14 nesta auditoria.

### Correção pós-revisão — AP-16, valores de borda

A revisão encontrou partes do AP-16 ("números com tipo e faixa") que estavam abertas apesar do placar 7/7. Os checks
anteriores só testavam exemplos escritos à mão:
- `{"preco": NaN}`/`Infinity` → 201; o SQLite grava `NULL` e todo pedido com o produto dava 500 (`TypeError`);
- inteiro > 2⁶³ em `usuario_id`, `preco`/`estoque`, `?offset` e em todo `<int:id>` de path (7 rotas) → 500
  (`OverflowError: Python int too large to convert to SQLite INTEGER`);
- `?preco_min=nan`/`inf` aceitos; `estoque` aceitava fração.

Correção: `views/validators.py` exige número finito e `|v| ≤ INTEIRO_MAX` (2⁶³−1, `models/constantes.py`), `estoque`
inteiro e query numérica finita; `views/converters.py` limita `<int:...>` a `INTEIRO_MAX` (fora da faixa → 404, como id
inexistente). Entradas que antes davam 201/500 passam a dar 400/404 — escopo do BC-5.
Prova: `scripts/edge-inputs.sh` (109 variantes sobre `rotas.tsv`, com token de admin) → 0 falhas, nenhum Traceback;
nova linha AP-16 em `recomendacoes.tsv`; `recommendations.sh` → CRITICAL 6/6 | HIGH 7/7 (42/42 ações), com o check
de contrato rodando o smoke na hora (admin 30/31 = baseline, divergência = BC-2).
