```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3 + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1 / SQLAlchemy 2.1.10, SQLite)
Files:   15 analyzed | 1158 lines of code
Routes:  22 endpoints
Date:    2026-12-12
================================
```

## Summary

| Severidade | Findings |
|---|---|
| CRITICAL | 4 |
| HIGH | 4 |
| MEDIUM | 4 |
| LOW | 3 |
| **Total** | **15** |

Nível de organização: **Nível 2 — camadas nominais.** Evidência: `services/` nunca é
importado (teste 1); `routes/*.py` fazem 75 chamadas diretas a `Model.query` / `db.session`
(teste 2: report 31, task 24, user 20); `Task.validate_status`, `Task.validate_priority`,
`Task.is_overdue`, `User.is_admin` e 10 dos 12 helpers de `utils/helpers.py` nunca são
chamados (teste 3).

## Findings

### [CRITICAL] Ausência total de autenticação e autorização (AP-05)

- **File:** `routes/user_routes.py:210`
- **Occurrences:** 18 rotas sensíveis sem guard + 3 falhas de autorização
  - `routes/task_routes.py:11` — `GET /tasks`
  - `routes/task_routes.py:65` — `GET /tasks/<id>`
  - `routes/task_routes.py:85` — `POST /tasks`
  - `routes/task_routes.py:156` — `PUT /tasks/<id>`
  - `routes/task_routes.py:225` — `DELETE /tasks/<id>`
  - `routes/task_routes.py:240` — `GET /tasks/search`
  - `routes/task_routes.py:273` — `GET /tasks/stats`
  - `routes/user_routes.py:10` — `GET /users` (lista e-mail de todos os usuários)
  - `routes/user_routes.py:27` — `GET /users/<id>`
  - `routes/user_routes.py:92` — `PUT /users/<id>` (qualquer um altera senha/role/`active` de qualquer conta)
  - `routes/user_routes.py:134` — `DELETE /users/<id>` (IDOR: qualquer um apaga qualquer conta e suas tasks)
  - `routes/user_routes.py:153` — `GET /users/<id>/tasks`
  - `routes/report_routes.py:12` — `GET /reports/summary` (produtividade de todos os usuários)
  - `routes/report_routes.py:103` — `GET /reports/user/<id>` (e-mail + estatísticas)
  - `routes/report_routes.py:157` — `GET /categories`
  - `routes/report_routes.py:167` — `POST /categories`
  - `routes/report_routes.py:190` — `PUT /categories/<id>`
  - `routes/report_routes.py:211` — `DELETE /categories/<id>`
  - `routes/user_routes.py:210` — `/login` devolve `'fake-jwt-token-' + str(user.id)`: token previsível e nunca validado em lugar nenhum
  - `routes/user_routes.py:52` / `routes/user_routes.py:71-78` — `POST /users` anônimo aceita `role` do body: auto-cadastro como `admin`
  - `routes/user_routes.py:119-125` — `PUT /users/<id>` aceita `role` e `active` de qualquer chamador (escalada de privilégio)
- **Description:** Nenhum decorator/middleware de autenticação existe no projeto. `User.is_admin`
  (`models/user.py:34`) nunca é chamado. O login emite um "token" literal que nenhuma rota verifica.
- **Impact:** **Verificado em execução.** `POST /users` com `{"role":"admin","password":"1234"}`
  sem credencial nenhuma criou um usuário `admin`; `GET /users` anônimo devolveu 200 com e-mails e
  hashes de todos. Qualquer cliente lê, altera e apaga qualquer usuário, task ou categoria.
- **Recommendation:** `/login` passa a emitir token assinado (itsdangerous, já dependência do Flask,
  chave de `SECRET_KEY` via env) mantendo a chave `token` na resposta; criar `require_auth`,
  `require_role('admin')` e `require_owner_or_admin` e aplicar a **todas** as 18 rotas pela matriz
  abaixo; `POST /users` anônimo só cria `role='user'` (outro role exige admin); `PUT /users` só
  altera `role`/`active` se o chamador for admin. (T-16) — **BC-1**

| Classe | Rotas |
|---|---|
| Pública | `GET /`, `GET /health`, `POST /login`, `POST /users` (só `role=user` sem credencial) |
| Autenticado | `GET /tasks`, `GET /tasks/<id>`, `POST /tasks`, `GET /tasks/search`, `GET /tasks/stats`, `GET /categories` |
| Dono ou admin | `GET /users/<id>`, `PUT /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>`, `PUT /tasks/<id>`, `DELETE /tasks/<id>` (dono = `task.user_id`; editar e apagar a mesma task exigem a mesma permissão) |
| Admin | `GET /users`, `DELETE /users/<id>`, `GET /reports/summary`, `POST /categories`, `PUT /categories/<id>`, `DELETE /categories/<id>` |
| Remover | nenhuma (não há rota de SQL/código livre) |

### [CRITICAL] Credenciais, segredos e debugger remoto hardcoded (AP-01)

- **File:** `app.py:13`
- **Occurrences:** 6
  - `app.py:13` — `SECRET_KEY` literal
  - `services/notification_service.py:9-10` — usuário e senha SMTP literais
  - `services/notification_service.py:7-8` — host/porta SMTP literais
  - `app.py:34` — `debug=True` com `host='0.0.0.0'`: **verificado**, `GET /console` (debugger Werkzeug) respondeu 200
  - `seed.py:19`, `seed.py:26`, `seed.py:33` — senhas dos usuários do seed (inclusive o admin) literais e triviais
  - `app.py:11` — URI do banco literal (configuração, não segredo, mas sem override por ambiente)
- **Description:** Toda a configuração sensível está no código; não há leitura de variável de ambiente
  em lugar nenhum, embora `python-dotenv` esteja no `requirements.txt`.
- **Impact:** Quem tem o repositório forja sessões (quando houver token assinado com essa chave), usa a
  conta SMTP e entra como admin do seed. O debugger exposto em `0.0.0.0` dá execução de código a quem
  obtiver o PIN.
- **Recommendation:** `src/config/settings.py` lê `SECRET_KEY`, `DATABASE_URL`, `FLASK_DEBUG`, `HOST`,
  `PORT`, `SMTP_*` e `SEED_*_PASSWORD` de env (`python-dotenv`); `.env.example` com `CHANGE_ME`; `.env`
  e `instance/` no `.gitignore`; `debug` default `False`; app recusa subir sem `SECRET_KEY`. Os valores
  atuais devem ser considerados vazados e rotacionados. (T-01)

### [CRITICAL] Senha com MD5 sem salt (AP-04)

- **File:** `models/user.py:29`
- **Occurrences:** 2
  - `models/user.py:29` — `set_password`: `hashlib.md5(pwd.encode()).hexdigest()`
  - `models/user.py:32` — `check_password`: comparação de hash com `==` (não constante no tempo)
- **Description:** Hash rápido, sem salt, comparado com `==`.
- **Impact:** **Verificado.** O hash do admin exposto pela API é `81dc9bdb52d04dc20036dbd8313ed055` =
  `md5("1234")`, revertido em qualquer rainbow table.
- **Recommendation:** `werkzeug.security.generate_password_hash` / `check_password_hash`. Hashes MD5
  legados continuam aceitos no login e são re-hasheados na hora (migração transparente, sem BC). (T-10)

### [CRITICAL] Hash de senha e traceback vazados na resposta (AP-06)

- **File:** `models/user.py:21`
- **Occurrences:** 5
  - `models/user.py:21` — `User.to_dict()` inclui `'password'`, devolvido por:
  - `routes/user_routes.py:33` — `GET /users/<id>`
  - `routes/user_routes.py:85`, `routes/user_routes.py:129` — `POST /users`, `PUT /users/<id>`
  - `routes/user_routes.py:209` — `POST /login` (objeto `user`)
  - `app.py:34` — `debug=True`: todo 500 devolve a página do debugger com traceback e caminho absoluto
    (verificado: `GET /tasks/search?priority=abc` expôs `.../task-manager-api/routes/task_routes.py`
    e `ValueError: invalid literal for int()`)
- **Description:** Serialização do model despeja o hash; erro não tratado vira página HTML de debug.
- **Impact:** Hash MD5 (ver AP-04) entregue a qualquer cliente; estrutura interna do servidor exposta.
- **Recommendation:** Remover `password` de `to_dict()` (**BC-2**); debug off + handler central
  devolvendo `{"error": ...}` JSON genérico em 500 (T-07, T-10).

### [HIGH] Camada fantasma: services, métodos de model, helpers e dependências não usados (AP-14)

- **File:** `services/notification_service.py:4`
- **Occurrences:** 8
  - `services/notification_service.py:4` — `NotificationService` nunca importado
  - `models/task.py:38`, `models/task.py:45` — `validate_status`, `validate_priority` nunca chamados; regra reescrita em `routes/task_routes.py:110`, `:113`, `:177`, `:182`
  - `models/task.py:50` — `is_overdue` nunca chamado; regra copiada 6x (ver AP-17)
  - `models/user.py:34` — `is_admin` nunca chamado
  - `utils/helpers.py:19-108` — `validate_email`, `sanitize_string`, `generate_id`, `log_action`, `parse_date`, `is_valid_color`, `process_task_data` nunca chamados
  - `utils/helpers.py:110-116` — `VALID_STATUSES`, `VALID_ROLES`, `MIN_*`, `DEFAULT_*` nunca usados; literais repetidos nas rotas
  - `routes/report_routes.py:7` — `format_date`, `calculate_percentage` importados e não chamados
  - `requirements.txt:4-6` — `marshmallow`, `requests`, `python-dotenv` declarados e nunca importados
- **Description:** A estrutura `models/ services/ utils/` sugere camadas, mas a lógica vive inline nas rotas.
- **Impact:** Duas cópias de cada regra (status válido, atraso, prioridade) que já divergem: `process_task_data`
  aceita data `dd/mm/YYYY`, as rotas não.
- **Recommendation:** Ativar o que é regra do domínio (status/prioridade/atraso/is_admin → model e
  service, constantes → `models/constants.py`) e consumi-lo das rotas; **remover** `NotificationService`
  (nunca ligado a nada; ativá-lo inventaria comportamento — envio de e-mail), os helpers mortos,
  `marshmallow` e `requests`. `python-dotenv` passa a ser usado (AP-01). (T-04)

### [HIGH] Regra de negócio e acesso a dados nas rotas — Fat Controller + camada pulada (AP-07 / AP-10)

- **File:** `routes/report_routes.py:12-101`
- **Occurrences:** 75 acessos ao banco em 3 arquivos de rota; 8 handlers gordos
  - `routes/report_routes.py:12-101` — `summary_report`: 12 counts, cálculo de atraso, produtividade por usuário e montagem do JSON no handler
  - `routes/report_routes.py:103-155` — `user_report`: estatísticas calculadas no handler
  - `routes/task_routes.py:11-63` — `get_tasks`: serialização manual + atraso + lookup de user/categoria
  - `routes/task_routes.py:85-154`, `routes/task_routes.py:156-223` — create/update: validação, parse de data, tags e persistência
  - `routes/user_routes.py:42-90`, `routes/user_routes.py:92-132` — create/update de usuário com validação e persistência inline
  - `routes/user_routes.py:185-211` — `login`: regra de autenticação no handler
  - `routes/report_routes.py:157-223` — CRUD de categorias registrado no blueprint de **relatórios** (dois domínios no mesmo arquivo)
  - `routes/report_routes.py` (31), `routes/task_routes.py` (24), `routes/user_routes.py` (20) — chamadas `Model.query` / `db.session` diretas
- **Description:** Rotas consultam o banco, aplicam regra e serializam; não existe camada entre HTTP e ORM.
- **Impact:** Nenhuma regra é testável sem subir HTTP; a mesma regra é reimplementada (e diverge) em cada handler.
- **Recommendation:** Repositórios em `src/models/*_repository.py` (único lugar com `db.session`), services
  em `src/services/` com a regra, rotas finas em `src/routes/` só com parse de request → service → resposta;
  categorias ganham `category_routes.py`. (T-03, T-04, T-05)

### [HIGH] Validação ausente/divergente, incluindo política de senha (AP-16, promovido)

- **File:** `routes/user_routes.py:64`
- **Occurrences:** 11
  - `routes/user_routes.py:64`, `routes/user_routes.py:115` — senha mínima de 4 caracteres (create e update)
  - `routes/task_routes.py:113`, `routes/task_routes.py:182` — `priority` comparado sem checar tipo: **verificado** `{"priority":"1"}` → 500 `TypeError`
  - `routes/task_routes.py:167` — update chama `len(data['title'])` sem checar `None`: **verificado** `{"title":null}` → 500
  - `routes/task_routes.py:261`, `routes/task_routes.py:264` — `int()` em query param sem tratamento: **verificado** `?priority=abc` → 500
  - `routes/report_routes.py:196-197` — `update_category` usa `'name' in data` sem checar se `data` é dict; aceita `name` vazio (create exige, `:174`)
  - `routes/report_routes.py:180`, `routes/report_routes.py:202` — `color` gravado sem validação (`is_valid_color` existe e não é usado)
  - `routes/user_routes.py:102-103` — update aceita `name` vazio (create exige, `:54`)
  - `routes/user_routes.py:124-125` — `active` gravado sem checar tipo
  - `routes/task_routes.py:92-100` — `title` não-string → `len()` levanta `TypeError` → 500
- **Description:** Create e update validam coisas diferentes; tipos nunca são checados.
- **Impact:** Entradas comuns derrubam o handler em 500 (com traceback, ver AP-06). **Promovido a HIGH**
  porque atinge o caminho de autenticação: senha de 4 caracteres + MD5 sem salt.
- **Recommendation:** Validadores únicos por entidade em `src/services/` (ou `src/models/validators.py`),
  usados por create e update; tipo/formato inválido → 400. Senha mínima 8 (**BC-3**). (T-09, T-10)

### [HIGH] Erro engolido e sem tratamento centralizado (AP-11)

- **File:** `routes/task_routes.py:62`
- **Occurrences:** 16
  - `routes/task_routes.py:62` — `except:` pelado envolvendo todo `GET /tasks`
  - `routes/task_routes.py:137`, `:204`, `:236` — `except:` pelado
  - `routes/task_routes.py:151`, `:221` — `except Exception` → 500 genérico copiado
  - `routes/user_routes.py:87`, `:130`, `:149` — idem
  - `routes/report_routes.py:186`, `:207`, `:221` — idem
  - `utils/helpers.py:46`, `:49`, `:88` — `except:` pelado
  - `services/notification_service.py:23` — erro de SMTP só vai para `print`
- **Description:** Nenhum `@app.errorhandler`; cada handler repete `try/except → rollback → 500`, e
  `except:` pelado captura até `KeyboardInterrupt`/`SystemExit`.
- **Impact:** Erros reais somem (sem log), e o que escapa dos `try` vira traceback HTML (AP-06).
- **Recommendation:** `src/middlewares/error_handler.py` com handlers para erro de validação (400),
  não encontrado (404), conflito (409), `HTTPException` e genérico (500 com log via `logging`);
  remover os `try/except` repetidos; trocar `except:` por exceções específicas. (T-07)

### [MEDIUM] N+1 queries e agregação em Python (AP-15)

- **File:** `routes/task_routes.py:41-57`
- **Occurrences:** 6
  - `routes/task_routes.py:41-57` — `GET /tasks` = **1 + 2N** queries (`User.query.get` e `Category.query.get` por task, com `relationship` disponível)
  - `routes/user_routes.py:22` — `len(u.tasks)` no laço: `GET /users` = 1 + N
  - `routes/report_routes.py:55-56` — query de tasks por usuário no laço: 1 + N
  - `routes/report_routes.py:163` — `count()` por categoria no laço: 1 + N
  - `routes/report_routes.py:15-28` — 12 `count()` separados onde 2 `GROUP BY` resolvem
  - `routes/user_routes.py:140-142` — delete de tasks um a um no laço
- **Impact:** Latência linear no volume de dados; com 1.000 tasks, `GET /tasks` faz 2.001 queries.
- **Recommendation:** `joinedload`/`selectinload` e `GROUP BY` nos repositórios; delete em lote. (T-08)

### [MEDIUM] Duplicação de regra e serialização (AP-17)

- **File:** `routes/task_routes.py:30-39`
- **Occurrences:** 5 grupos
  - Cálculo de "atrasada" copiado 6x: `routes/task_routes.py:30-39`, `:71-80`, `:283-287`, `routes/report_routes.py:33-36`, `:132-135`, `routes/user_routes.py:171-180` (original não usado: `models/task.py:50`)
  - Serialização de task reescrita: `routes/task_routes.py:17-28`, `routes/user_routes.py:162-169` (já existe `Task.to_dict`)
  - Validação de task copiada entre create (`routes/task_routes.py:92-144`) e update (`:166-213`) e em `utils/helpers.py:57-108`
  - Regex de e-mail 3x: `routes/user_routes.py:61`, `:106`, `utils/helpers.py:21`
  - Contagem por status duplicada: `routes/task_routes.py:275-279` e `routes/report_routes.py:19-22`
- **Impact:** Regras já divergem (formato de data aceito, mensagens de erro); a próxima mudança de regra será aplicada em parte dos lugares.
- **Recommendation:** Uma implementação por regra no model/service, consumida por todos. (T-04, T-12)

### [MEDIUM] APIs deprecated em uso (AP-18)

- **File:** `routes/task_routes.py:67`
- **Occurrences:** 2 APIs, 39 chamadas (+ MD5, contado no AP-04) — ver tabela [APIs Deprecated](#apis-deprecated)
- **Impact:** `datetime.utcnow()` emite `DeprecationWarning` em Python 3.12 e será removido;
  `Query.get()` é legado em SQLAlchemy 2.x (instalado 2.1.10, sem pin no manifesto).
- **Recommendation:** `datetime.now(timezone.utc)` (gravando naive UTC para manter o formato da
  resposta) e `db.session.get(Model, id)`; fixar `SQLAlchemy` no `requirements.txt`. (T-11)

### [MEDIUM] Configuração e middleware inseguros (AP-19)

- **File:** `app.py:15`
- **Occurrences:** 3
  - `app.py:15` — `CORS(app)` libera qualquer origem
  - `routes/user_routes.py:185` — `/login` sem rate limiting (força bruta contra senhas de 4 caracteres)
  - `routes/task_routes.py:14`, `routes/user_routes.py:12` — listagens sem paginação
- **Recommendation:** Origens via `CORS_ORIGINS` (**BC-5**); rate limit em `/login` (**BC-4**);
  paginação opt-in por `?page=&per_page=` sem mudar o default (aditivo, sem BC). (T-01, T-09)

### [LOW] Magic numbers e strings (AP-20)

- **File:** `routes/task_routes.py:110`
- **Occurrences:** 6
  - Lista de status literal: `routes/task_routes.py:110`, `:177`, `utils/helpers.py:75`, `models/task.py:39`
  - Lista de roles literal: `routes/user_routes.py:71`, `:120`
  - `'#000000'`: `routes/report_routes.py:180`, `models/category.py:10`
  - `t.priority <= 2` significando "alta prioridade": `routes/report_routes.py:129`
  - Mapa prioridade → nome (`critical`…`minimal`) implícito em `routes/report_routes.py:24-28` / `:84-88`
  - Limites `3`/`200` de título e `4` de senha: `routes/task_routes.py:96`, `:99`, `routes/user_routes.py:64`
- **Recommendation:** `src/models/constants.py`. (T-12)

### [LOW] Ruído de legibilidade (AP-21)

- **File:** `app.py:7`
- **Occurrences:** 5 categorias
  - Imports não usados: `app.py:7` (`os, sys, json`), `routes/task_routes.py:7` (`json, os, sys, time`), `routes/user_routes.py:6` (`hashlib, json`), `routes/report_routes.py:8`, `models/task.py:3`, `utils/helpers.py:3-7`
  - `print` como log: `routes/task_routes.py:149`, `:153`, `:219`, `:234`, `routes/user_routes.py:83`, `:89`, `:147`
  - `type(x) == list`: `routes/task_routes.py:141`, `:210`, `utils/helpers.py:103`
  - `if cond: return True else: return False`: `models/task.py:40-43`, `models/user.py:35-38`
  - `x = x + 1` em contadores: `routes/report_routes.py:37`, `:61`, `:121-127`
- **Recommendation:** `logging`, `isinstance`, `return cond`, `+=`, remover imports. (T-11, T-12)

### [LOW] Curingas do LIKE não escapados na busca (AP-16, rebaixado)

- **File:** `routes/task_routes.py:252-253`
- **Description:** `Task.title.like(f'%{query}%')` — o ORM parametriza (não é injection), mas `%` e `_`
  digitados pelo usuário viram curinga.
- **Impact:** `?q=%` devolve todas as tasks; resultado de busca incorreto, sem risco de segurança.
- **Recommendation:** `like(..., escape='\\')` com escape de `%`/`_` no repositório. (T-09)

## APIs Deprecated

| Obsoleto | Ocorrências | Equivalente moderno |
|---|---|---|
| `datetime.utcnow()` | `routes/task_routes.py:31`, `:72`, `:215`, `:285`; `routes/report_routes.py:35`, `:42`, `:45`, `:71`, `:133`; `routes/user_routes.py:172`; `models/task.py:15`, `:16` (2x), `:52`; `models/user.py:14`; `models/category.py:11`; `utils/helpers.py:38`; `services/notification_service.py:35`; `seed.py:66`, `:67`, `:69`, `:70`, `:74` (23x) | `datetime.now(timezone.utc)` |
| `Model.query.get(id)` | `routes/task_routes.py:42`, `:51`, `:67`, `:117`, `:122`, `:158`, `:188`, `:195`, `:227`; `routes/user_routes.py:29`, `:94`, `:136`, `:155`; `routes/report_routes.py:105`, `:192`, `:213` (16x) | `db.session.get(Model, id)` |
| `hashlib.md5` para senha | `models/user.py:29`, `:32` (ver AP-04) | `werkzeug.security.generate_password_hash` |

Detecção executada: grep do catálogo Python + `python -W error::DeprecationWarning -c "import app"`
(boot limpo; os `utcnow` só disparam em runtime — confirmado no stderr do `seed.py`).

## Breaking changes propostos

1. **BC-1 [obrigatório — fecha AP-05] — Autenticação e autorização.** As 18 rotas não públicas
   passam a exigir `Authorization: Bearer <token>`: sem token → `401`; papel insuficiente ou recurso
   alheio → `403` (inclui `PUT` e `DELETE /tasks/<id>` de task de outro responsável). `POST /login` mantém as chaves (`message`, `user`, `token`), mas `token` vira token
   assinado com expiração. `POST /users` anônimo com `role` ≠ `user` → `403`. `PUT /users/<id>` alterando
   `role`/`active` sem ser admin → `403`.
2. **BC-2 [obrigatório — fecha AP-06] — `password` sai das respostas.** Chave removida do objeto
   usuário em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`. Erros 500 passam a
   responder JSON `{"error": ...}` em vez da página HTML do debugger.
3. **BC-3 [obrigatório — fecha AP-16] — Senha mínima de 8 caracteres.** `POST /users` e
   `PUT /users/<id>` com senha de 4–7 caracteres: `201/200` → `400`. Senhas dos usuários do seed passam
   a vir de env (`SEED_*_PASSWORD`).
4. **BC-4 [opcional — AP-19] — Rate limit em `/login`.** Após N tentativas falhas por IP/janela, `429`.
5. **BC-5 [opcional — AP-19] — CORS restrito.** Só origens listadas em `CORS_ORIGINS` recebem
   cabeçalhos CORS (afeta clientes de navegador em outra origem; não muda status HTTP).

Não são breaking changes: entrada inválida que hoje dá `500` passando a dar `400` (AP-16, corrige
defeito); paginação opt-in; hashes MD5 legados continuam aceitos no login e são migrados.

## Baseline de comportamento

34/34 requisições responderam (22/22 endpoints, 0 × 5xx), após `python seed.py` em banco limpo.
Nenhuma rota excluída do smoke; rotas destrutivas e de criação operam sobre recursos criados pelo
próprio smoke (task 11, categoria 5, usuário 4) e rodam por último em cada grupo.

```
================================
Total: 15 findings
================================
```

## Resultado da refatoração (Fase 3)

| Severidade | Resolvidos | Não resolvidos |
|---|---|---|
| CRITICAL | 4/4 | — |
| HIGH | 4/4 | — |
| MEDIUM | 4/4 | — |
| LOW | 3/3 | — |

Breaking changes aplicados: BC-1, BC-2, BC-3, BC-4, BC-5. Recusados: nenhum.
Smoke anônimo: 18/18 rotas sensíveis → 401 (26 requisições do smoke; as 8 públicas inalteradas).
Smoke autenticado (admin): 34/34 = baseline; bodies com as mesmas chaves e valores (exceto `password`, removido por BC-2, e `token`, agora assinado).

Verificado em execução: usuário comum → 403 em rota admin e em recurso alheio, 200 no próprio (`PUT`/`DELETE /tasks/<id>` de task de outro → 403); cadastro
anônimo com `role=admin` → 403; token adulterado ou `fake-jwt-token-1` → 401; 6ª tentativa de login
falha → 429; hash MD5 legado aceito no login e regravado como `scrypt`.

Decisões e mudanças intencionais:
- Escrita em task (`PUT` e `DELETE /tasks/<id>`) exige ser o responsável (`task.user_id`) ou admin, pela mesma checagem em `TaskService._ensure_owner_or_admin`; leitura de tasks continua aberta a qualquer usuário autenticado.
- AP-14: `NotificationService` e `utils/helpers.py` **removidos** (nunca usados; ativar o serviço
  inventaria envio de e-mail). Métodos de model (`validate_status`, `validate_priority`, `is_overdue`,
  `is_admin`) e constantes passaram a ser a única implementação da regra.
- Update de task/usuário/categoria valida igual ao create; mensagem de data inválida no update
  passou a ser a do create (`... Use YYYY-MM-DD`).
- Entrada malformada que dava 500 (traceback HTML) agora dá 400 JSON; rota inexistente devolve 404 JSON.
- `?page=&per_page=` opt-in em `GET /tasks` e `GET /users`; sem os params a resposta é a de antes.
- `md5` permanece em `src/models/user.py:45` **só para verificar** hash legado e migrá-lo no login.
- Os segredos que estavam no código (`SECRET_KEY`, senha SMTP, senhas do seed) continuam no
  histórico do git: considere-os vazados e rotacione.
