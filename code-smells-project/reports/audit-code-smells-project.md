```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3 + Flask 3.1.1 (flask-cors 5.0.1, sqlite3 cru)
Files:   4 analyzed | 780 lines of code
Routes:  19 endpoints
Date:    2026-12-12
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

Nível de organização: **Nível 1 — monolito flat.** `app.py`, `controllers.py`, `models.py` e `database.py` soltos na raiz; `app.py` mistura config, registro de rotas e SQL; `models.py` mistura acesso a dados, serialização e regra de negócio.

## Findings

### [CRITICAL] SQL Injection por concatenação (AP-02)

- **File:** `models.py:109-111`
- **Occurrences:** 15 (valor vindo de body, path ou query string)
  - `models.py:109-111` — `login_usuario`: `email` e `senha` concatenados no `WHERE`
  - `models.py:28` — `get_produto_por_id`
  - `models.py:47-50` — `criar_produto`: `nome`, `descricao`, `categoria` entre aspas
  - `models.py:57-61` — `atualizar_produto`
  - `models.py:68` — `deletar_produto`
  - `models.py:92` — `get_usuario_por_id`
  - `models.py:126-129` — `criar_usuario`: `nome`, `email`, `senha`
  - `models.py:140` — `criar_pedido`: `item["produto_id"]` do body
  - `models.py:148-151` — `criar_pedido`: `usuario_id` do body sem tipo
  - `models.py:155` — `criar_pedido`: segundo SELECT por `produto_id`
  - `models.py:157-161` — `criar_pedido`: INSERT de item com `quantidade` do body
  - `models.py:163-166` — `criar_pedido`: UPDATE de estoque com `quantidade` do body
  - `models.py:174` — `get_pedidos_usuario`
  - `models.py:279-281` — `atualizar_status_pedido`
  - `models.py:289-299` — `buscar_produtos`: `termo` e `categoria` da query string em `LIKE`/`=`
- **Description:** Todas as queries de runtime são strings montadas com `+`. Nenhuma usa placeholder,
  embora o seed (`database.py:70-73`, `database.py:80-83`) já use `?`. Além das 15, `models.py:188`,
  `:192`, `:220`, `:224` concatenam ids lidos do próprio banco (não exploráveis, mas mesmo padrão).
- **Impact:** **Verificado em execução.** `POST /login` com
  `{"email": "admin@loja.com' OR '1'='1", "senha": "x"}` retornou HTTP 200 e autenticou sem senha.
  Qualquer campo de texto de produto/usuário permite reescrever ou apagar tabelas.
- **Recommendation:** Trocar as 15 ocorrências (e as 4 internas) por queries com `?` e tupla de
  parâmetros, dentro de repositórios por agregado; `buscar_produtos` monta só a lista de cláusulas
  fixas e passa `termo`/`categoria`/faixas como parâmetros. (T-02)

### [CRITICAL] Endpoint sensível sem autenticação ou autorização (AP-05)

- **File:** `app.py:11-30`, `app.py:47-78`
- **Occurrences:** 12 rotas não públicas, zero guards no projeto (`rg "login_required|token|before_request"` vazio)
  - `app.py:59-78` — `POST /admin/query`: executa o SQL do body (`cursor.execute(query)`, `app.py:69`)
  - `app.py:47-57` — `POST /admin/reset-db`: apaga as 4 tabelas
  - `app.py:18` — `GET /usuarios`: lista todos os usuários (com senha, ver AP-06)
  - `app.py:19` — `GET /usuarios/<id>`: IDOR, dado pessoal de qualquer usuário
  - `app.py:14` — `POST /produtos`
  - `app.py:15` — `PUT /produtos/<id>`
  - `app.py:16` — `DELETE /produtos/<id>`
  - `app.py:23` — `POST /pedidos`: cria pedido em nome de qualquer `usuario_id` do body
  - `app.py:24` — `GET /pedidos`: todos os pedidos de todos os clientes
  - `app.py:25` — `GET /pedidos/usuario/<usuario_id>`: IDOR
  - `app.py:26` — `PUT /pedidos/<id>/status`: qualquer um aprova/cancela pedido
  - `app.py:28` — `GET /relatorios/vendas`: faturamento da loja
  - `controllers.py:167-186` — `POST /login` autentica mas não emite credencial nenhuma
- **Description:** Não existe noção de identidade depois do login. Toda rota é anônima.
- **Impact:** **Verificado em execução** (baseline): `POST /admin/query` com SQL livre e
  `POST /admin/reset-db` responderam 200 sem credencial. Qualquer pessoa na rede lê o banco inteiro,
  altera preços, muda status de pedidos ou zera a loja.
- **Recommendation:** T-16 cobrindo **todas** as 12 rotas: `/login` passa a emitir token assinado
  (`itsdangerous`, segredo de env, expiração nomeada) em chave nova `token` (aditiva). Classificação:
  - **Pública:** `GET /`, `GET /health` (sem segredo), `GET /produtos`, `GET /produtos/<id>`, `GET /produtos/busca`, `POST /usuarios`, `POST /login`
  - **Autenticado (próprio usuário ou admin):** `POST /pedidos` — `usuario_id` do body tem que ser o do token, salvo admin
  - **Dono ou admin:** `GET /usuarios/<id>`, `GET /pedidos/usuario/<usuario_id>`
  - **Admin:** `GET /usuarios`, `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`
  - **Remover:** `POST /admin/query` (guard não resolve SQL arbitrário) — BC-2
  Senha do admin do seed passa a vir de env. (T-16)

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)

- **File:** `app.py:7`
- **Occurrences:** 6
  - `app.py:7` — `SECRET_KEY` literal
  - `app.py:8` — `DEBUG = True` literal
  - `app.py:88` — `app.run(host="0.0.0.0", port=5000, debug=True)`: debugger Werkzeug exposto na rede
  - `controllers.py:289` — mesma `SECRET_KEY` repetida como literal na resposta do `/health`
  - `controllers.py:288` — `"debug": True` literal
  - `database.py:76-78` — senhas dos 3 usuários do seed (inclusive admin) em texto puro no código
- **Description:** Segredo de assinatura, flag de debug, bind de rede e senhas do seed são literais.
  Caminho do banco (`database.py:5`) também é literal e relativo ao cwd.
- **Impact:** Quem lê o repositório forja sessão Flask e entra como admin com a senha do seed.
  `debug=True` + `0.0.0.0` dá execução remota de código pelo console do Werkzeug.
- **Recommendation:** `src/config/settings.py` lendo `SECRET_KEY`, `FLASK_DEBUG`, `HOST`, `PORT`,
  `DB_PATH`, `ADMIN_SEED_PASSWORD`, `CLIENTE_SEED_PASSWORD` de env; `.env.example` com `CHANGE_ME`;
  `.env` já está no `.gitignore`; debug padrão off; `DB_PATH` resolvido a partir da raiz do projeto.
  Os 6 pontos saem do código. Rotacionar a chave (está no histórico git). (T-01)

### [CRITICAL] Dado sensível vazado na resposta (AP-06)

- **File:** `controllers.py:286-289`
- **Occurrences:** 20
  - `controllers.py:286-289` — `/health` devolve `secret_key`, `debug`, `db_path`
  - `models.py:83` — `get_todos_usuarios` serializa `senha` (`GET /usuarios`)
  - `models.py:99` — `get_usuario_por_id` serializa `senha` (`GET /usuarios/<id>`)
  - `controllers.py:12`, `:22`, `:62`, `:96`, `:109`, `:126`, `:134`, `:144`, `:165`, `:186`, `:220`, `:227`, `:235`, `:255`, `:262`, `:292` e `app.py:78` — `jsonify({"erro": str(e)})` com a exceção crua
- **Description:** Resposta HTTP carrega segredo de assinatura, senha de usuário e mensagem interna de exceção.
- **Impact:** **Verificado em execução.** `GET /health` tem chave `secret_key`; `GET /usuarios/1`
  tem chave `senha` com a senha do admin em claro; `POST /produtos` com `"preco":"10"` devolveu
  500 com `"'<' not supported between instances of 'str' and 'int'"`.
- **Recommendation:** Serializer de usuário sem `senha`; `/health` sem `secret_key`/`debug`/`db_path`
  (BC-3); handler central devolvendo mensagem genérica no 500 e logando a exceção (chave `erro`
  preservada). Todas as 20 ocorrências. (T-07 + T-10)

### [CRITICAL] Senha em texto puro (AP-04)

- **File:** `models.py:126-129`
- **Occurrences:** 3
  - `models.py:126-129` — `criar_usuario` grava `senha` crua
  - `models.py:109-111` — `login_usuario` compara senha crua no SQL
  - `database.py:75-83` — seed grava senhas cruas
- **Description:** Nenhum hash. A senha armazenada é a senha digitada.
- **Impact:** Qualquer leitura do banco (já possível via AP-02, AP-05, AP-06) entrega as senhas
  reais de todos os clientes, reutilizáveis em outros serviços.
- **Recommendation:** `werkzeug.security.generate_password_hash` no cadastro e no seed;
  login busca por email e verifica com `check_password_hash` (comparação constante). (T-10)

### [CRITICAL] God File (AP-03)

- **File:** `models.py:1-314`
- **Occurrences:** 3
  - `models.py:1-314` — acesso a dados de 3 domínios (produtos, usuários, pedidos) + serialização + regra de negócio (estoque/total `:139-146`, faixas de desconto `:256-262`)
  - `controllers.py:1-292` — HTTP + validação + notificações (`:208-210`, `:247-250`) + health com SQL direto, para 4 domínios
  - `app.py:1-88` — config, registro de 19 rotas e 2 handlers com SQL (`:47-78`)
- **Description:** Não há separação de camadas: cada arquivo cruza HTTP, regra e banco.
- **Impact:** Qualquer alteração de regra (ex.: desconto) exige mexer no módulo de SQL; nada é testável sem Flask + SQLite reais.
- **Recommendation:** Quebrar em `src/` por camada e por domínio: `models/` (entidades + repositórios),
  `controllers/` (regra), `views/` (blueprints + serializers), `infra/`, `config/`, `middlewares/`. (T-03, T-15)

### [HIGH] Validação ausente ou divergente (AP-16) — promovido de MEDIUM

- **File:** `controllers.py:195-201`
- **Occurrences:** 9
  - `controllers.py:195-201` — itens do pedido sem checagem de `quantidade` (tipo, > 0) nem de `produto_id`
  - `controllers.py:43-46` — `preco`/`estoque` comparados sem checar tipo
  - `controllers.py:64-90` — update não valida tamanho do nome nem categoria (create valida `:47-54`)
  - `controllers.py:153-158` — cadastro sem formato de email, sem duplicidade, sem política de senha
  - `controllers.py:118-121` — `float(preco_min/max)` sem tratamento
  - `controllers.py:169-170` — login sem body → `NoneType.get`
  - `controllers.py:239-240` — status sem body → `NoneType.get`
  - `database.py:26-35` — `usuarios.email` sem `UNIQUE`/`NOT NULL`
  - `controllers.py:148-158` — `nome`/`email`/`senha` aceitam qualquer tipo
- **Description:** Entrada usada sem checar tipo/faixa; regra de create diverge da de update.
- **Impact:** **Verificado em execução.** Pedido com `quantidade: -5` retornou 201 e **aumentou** o
  estoque do produto 3 de 30 para 35 (total negativo — caminho de pagamento, daí a promoção);
  mesmo email cadastrado 2x (201, 201) com senha `"1"` (caminho de autenticação);
  `preco:"10"`, `preco_min=abc`, login sem body → 500.
- **Recommendation:** Validadores por recurso em `views/` (T-09): tipo e faixa de `preco`/`estoque`,
  `quantidade` inteira > 0, `produto_id` inteiro, create e update com a mesma regra, `float()`
  protegido, body ausente → 400; email com formato, duplicidade checada no repositório + índice
  `UNIQUE` (T-09); senha mínima de 8 caracteres (T-10). Todas as 9 ocorrências → 400 (BC-4).

### [HIGH] Regra de negócio fora de lugar / Fat Controller (AP-07)

- **File:** `controllers.py:24-62`
- **Occurrences:** 7
  - `controllers.py:24-62` — `criar_produto`: 39 linhas de validação + lista de categorias literal `:52`
  - `controllers.py:64-96` — `atualizar_produto`: validação duplicada
  - `controllers.py:208-210` — notificações (email/SMS/push) disparadas no handler
  - `controllers.py:242` — estados de pedido literal no handler
  - `controllers.py:247-250` — reação a mudança de status no handler
  - `models.py:139-146` — verificação de estoque e cálculo de total na camada de SQL
  - `models.py:256-262` — faixas de desconto do relatório na camada de SQL
- **Description:** Regra de domínio espalhada entre handler HTTP e função de query.
- **Impact:** Desconto e checagem de estoque só são testáveis com banco; validação de produto já divergiu entre create e update (AP-16).
- **Recommendation:** Regra para `controllers/` (service por agregado) e entidades em `models/`;
  handler só lê request, chama controller, serializa; notificação vira `infra/notificador.py`. (T-04)

### [HIGH] Tratamento de erro sem centralização (AP-11)

- **File:** `controllers.py:6-12`
- **Occurrences:** 17 blocos `try/except Exception → 500`
  - `controllers.py:6`, `:15`, `:25`, `:65`, `:99`, `:112`, `:129`, `:137`, `:147`, `:168`, `:189`, `:223`, `:230`, `:238`, `:258`, `:265` e `app.py:68`
- **Description:** Nenhum `@app.errorhandler`; cada handler repete o mesmo `try/except` que converte qualquer erro (inclusive de validação) em 500.
- **Impact:** Erro de cliente vira 500 (verificado: login sem body → 500); vazamento de `str(e)` (AP-06) é consequência direta.
- **Recommendation:** Exceções de domínio (`ValidationError`, `NotFoundError`, `UnauthorizedError`,
  `ForbiddenError`) + `middlewares/error_handler.py` registrado no app; remover os 17 blocos. (T-07)

### [HIGH] Estado global mutável (AP-09)

- **File:** `database.py:4-11`
- **Occurrences:** 3
  - `database.py:4` — `db_connection = None` de módulo
  - `database.py:8` — `global db_connection` reatribuída em runtime
  - `database.py:10` — `check_same_thread=False`: uma conexão para todas as threads do servidor
- **Description:** Conexão SQLite única compartilhada entre requisições concorrentes.
- **Impact:** Duas requisições simultâneas compartilham o mesmo estado transacional: o `commit` de uma grava a escrita pela metade da outra.
- **Recommendation:** Conexão por requisição em `flask.g`, fechada no `teardown_appcontext`; DDL/seed numa função `init_db` chamada no boot. (T-06, T-13)

### [HIGH] Fluxo multi-escrita sem transação (AP-12)

- **File:** `models.py:133-169`
- **Occurrences:** 2
  - `models.py:133-169` — `criar_pedido`: INSERT pedido + N INSERT itens + N UPDATE estoque sem `BEGIN`/`ROLLBACK`; checagem de estoque (`:144`) separada do decremento (`:163-166`)
  - `app.py:51-55` — `reset-db`: 4 DELETEs sem rollback
- **Description:** Exceção no meio do laço deixa escritas pendentes na conexão global, que o próximo `commit` de qualquer requisição efetiva.
- **Impact:** Pedido sem itens ou estoque decrementado sem pedido; duas compras concorrentes passam pela checagem e deixam estoque negativo.
- **Recommendation:** Context manager de transação (`with conn:` / `BEGIN IMMEDIATE` + rollback) no repositório de pedidos e no reset. (T-13)

### [HIGH] Camada pulada (AP-10)

- **File:** `app.py:47-78`
- **Occurrences:** 3
  - `app.py:47-57` — rota `reset-db` com `cursor.execute` direto
  - `app.py:59-78` — rota `admin/query` com `cursor.execute` direto
  - `controllers.py:264-274` — `health_check` executa 4 queries direto
- **Description:** Rotas falam com o banco sem passar por camada de dados.
- **Impact:** Regra de acesso a dados duplicada fora dos repositórios; não há ponto único para transação ou auditoria.
- **Recommendation:** `reset-db` e health via repositório de sistema; `admin/query` removida (BC-2). (T-04, T-05)

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)

- **File:** `models.py:1`
- **Occurrences:** 3
  - `models.py:1` — `from database import get_db` usado em 15 funções
  - `controllers.py:3` — controller importa conexão global
  - `app.py:4` — app importa conexão global para as rotas admin
- **Description:** Toda função chama `get_db()` global; não há como trocar a conexão.
- **Impact:** Testar qualquer controller exige `loja.db` real no cwd.
- **Recommendation:** Repositórios recebem a conexão; controllers recebem repositórios; composition root em `src/app.py`. (T-05)

### [MEDIUM] N+1 queries (AP-15)

- **File:** `models.py:203-233`
- **Occurrences:** 4
  - `models.py:203-233` — `GET /pedidos` = 1 + N (itens por pedido) + M (produto por item) queries
  - `models.py:171-201` — `GET /pedidos/usuario/<id>` = mesmo padrão
  - `models.py:139-141` e `:154-156` — mesmo produto lido 2x por item no checkout
  - `models.py:239-254` — relatório em 5 queries onde 1 agregação resolve
- **Description:** Query dentro de laço.
- **Impact:** Latência cresce linear com o número de pedidos × itens.
- **Recommendation:** JOIN `itens_pedido`×`produtos` por lote de pedidos; uma leitura de produto por item; `SUM(CASE ...)` no relatório. (T-08)

### [MEDIUM] Duplicação de código (AP-17)

- **File:** `models.py:171-233`
- **Occurrences:** 4
  - `models.py:171-201` vs `:203-233` — funções idênticas exceto pelo `WHERE`
  - `models.py:12-21`, `:31-40`, `:304-313` — serialização de produto 3x
  - `models.py:79-86`, `:95-102` — serialização de usuário 2x
  - `controllers.py:28-46` vs `:72-90` — validação create/update copiada
- **Description:** Blocos equivalentes copiados.
- **Impact:** Já divergiu: update perdeu validações do create.
- **Recommendation:** Uma função de listagem de pedidos com filtro opcional; `from_row` por entidade; validador único. (T-04, T-12)

### [MEDIUM] Configuração e middleware inseguros (AP-19)

- **File:** `app.py:9`
- **Occurrences:** 3
  - `app.py:9` — `CORS(app)` libera qualquer origem
  - `models.py:7`, `:75`, `:206` — `SELECT *` sem paginação
  - `controllers.py:269-274` — health roda `COUNT(*)` em 3 tabelas a cada chamada
- **Description:** Configuração permissiva por padrão.
- **Impact:** Qualquer site chama a API pelo navegador do usuário; listagens crescem sem limite.
- **Recommendation:** Origens CORS via env (`CORS_ORIGINS`, default `*` para não quebrar clientes); paginação fica como BC-5 opcional. (T-01, T-09)

### [MEDIUM] API/estilo deprecated (AP-18)

- **File:** `controllers.py:8`
- **Occurrences:** 15 — `"texto" + str(x)` no lugar de f-string
  - `controllers.py:8`, `:11`, `:54`, `:57`, `:61`, `:106`, `:161`, `:179`, `:182`, `:208`, `:219`, `:248`, `:250`
  - `models.py:143`, `:145`
- **Description:** Concatenação com `str()` (estilo pré-3.6). Boot com `-W error::DeprecationWarning` não acusou nenhuma API deprecated de runtime.
- **Impact:** Legibilidade; mesmo hábito gerou o AP-02.
- **Recommendation:** f-strings. (T-11)

### [LOW] Ruído de legibilidade (AP-21)

- **File:** `controllers.py:8`
- **Occurrences:** 4 categorias
  - imports não usados: `database.py:2` (`os`), `models.py:2` (`sqlite3`)
  - `print` como log: `controllers.py:8`, `:11`, `:57`, `:61`, `:106`, `:161`, `:179`, `:182`, `:208-210`, `:219`, `:248`, `:250`; `app.py:56`, `:83-86` (emails de usuário no stdout `:161`, `:179`, `:182`)
  - nomes `cursor2`/`cursor3`: `models.py:187`, `:191`, `:219`, `:223`
  - `total = total + ...`: `models.py:146`
- **Description:** Ruído que esconde o fluxo.
- **Impact:** Sem nível de log nem destino configurável; PII no stdout.
- **Recommendation:** `logging` com logger por módulo, imports limpos, nomes descritivos, `+=`. (T-11, T-12)

### [LOW] Magic numbers e strings (AP-20)

- **File:** `models.py:256-262`
- **Occurrences:** 4
  - `models.py:256-262` — faixas `10000`/`5000`/`1000` e taxas `0.1`/`0.05`/`0.02`
  - `controllers.py:52` — lista de categorias literal
  - `controllers.py:242` — lista de status literal
  - `app.py:36` e `controllers.py:285` — versão `"1.0.0"` duplicada
- **Description:** Regra codificada em literais soltos.
- **Impact:** Mudar uma faixa de desconto ou adicionar status exige caçar literais.
- **Recommendation:** `models/constantes.py` com nomes. (T-12)

## APIs Deprecated

| Obsoleto | Ocorrências | Equivalente moderno |
|---|---|---|
| `"a" + str(b)` como estilo | `controllers.py:8` … `models.py:145` (15x) | f-string |

Nenhuma API deprecated de runtime: `python -W error::DeprecationWarning app.py` subiu e serviu requisições sem warning; nenhum uso de `utcnow`, `before_first_request`, `flask.Markup/escape`, `imp`, `distutils`.

## Breaking changes propostos

1. **BC-1 [obrigatório — fecha AP-05] — Credencial exigida em 11 rotas.** Sem `Authorization: Bearer <token>` → `401`; token sem permissão → `403`.
   Admin: `GET /usuarios`, `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`, `GET /pedidos`,
   `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`. Dono ou admin:
   `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`. Autenticado (próprio `usuario_id` ou admin): `POST /pedidos`.
   Antes 200/201 anônimo → depois 401. (`token` novo na resposta do `/login` é aditivo, não BC.)
2. **BC-2 [obrigatório — fecha AP-05] — `POST /admin/query` removida.** 200 → `404`.
3. **BC-3 [obrigatório — fecha AP-06] — Chaves removidas.** `GET /health` perde `secret_key`, `debug`, `db_path`;
   `GET /usuarios` e `GET /usuarios/<id>` perdem `senha`. Mensagem de 500 vira genérica (chave `erro` mantida).
4. **BC-4 [obrigatório — fecha AP-16] — Entrada inválida → 400.** Antes 500 ou 201: tipo errado em `preco`/`estoque`,
   `preco_min=abc`, body ausente em `/login` e `/pedidos/<id>/status`, `quantidade <= 0` ou não inteira, update com
   nome < 2/> 200 ou categoria inválida, email sem formato ou duplicado, senha < 8 caracteres.
5. **BC-5 [opcional — AP-19] — Paginação em `GET /produtos`, `/usuarios`, `/pedidos`** (`?page`/`?limit`, mudaria o formato de `dados`). Recomendação: recusar agora.

## Baseline de comportamento

19/19 endpoints responderam (28 casos em `.refactor-arch/rotas.tsv`, 0 respostas 5xx). Nenhuma rota excluída: `POST /admin/reset-db` roda por último. Banco recriado do zero antes de cada passada.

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
| MEDIUM | 3/4 | AP-19 — residual: CORS configurável via `CORS_ORIGINS` (padrão `*` para não quebrar clientes), sem paginação (BC-5 recusado) e `/health` ainda conta as 3 tabelas a cada chamada |
| LOW | 2/2 | — |

Breaking changes aplicados: BC-1, BC-2, BC-3, BC-4. Recusados: BC-5.
Smoke anônimo: 11/11 rotas sensíveis (17 casos do `rotas.tsv`) → 401; `POST /admin/query` → 404. Smoke autenticado (admin): 27/28 = baseline; a única divergência é `POST /admin/query` → 404 (BC-2).

Mudanças intencionais de comportamento registradas:
- `PUT /produtos/<id>` passa a validar nome (2–200) e categoria como o cadastro (BC-4).
- Respostas de erro ganham a chave `"sucesso": false` (aditivo); `POST /login` ganha `token` (aditivo).
- Senhas do seed vêm de `ADMIN_SEED_PASSWORD` / `CLIENTE_SEED_PASSWORD` (João e Maria compartilham a senha de cliente).
- Um `loja.db` antigo, com senhas em texto puro, não autentica mais: recrie o banco (migração de senhas não foi feita, precisa de aval).
- A `SECRET_KEY` antiga está no histórico do git: precisa ser rotacionada.
