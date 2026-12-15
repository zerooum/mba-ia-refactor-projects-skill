```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.12 + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1 / SQLAlchemy 2.1.10)
Files:   14 analyzed | 1158 lines of code
Routes:  22 endpoints
Date:    2026-12-14
================================
```

## Summary

| Severidade | Findings |
|---|---|
| CRITICAL | 4 |
| HIGH | 5 |
| MEDIUM | 5 |
| LOW | 2 |
| **Total** | **16** |

Nível de organização: **Nível 2: camadas nominais.** Os diretórios `models/`, `routes/`, `services/` e `utils/` existem, mas:

- `services/` nunca é importado.
- As rotas fazem 77 chamadas ORM diretas.
- As regras de domínio do model (`validate_status`, `validate_priority`, `is_overdue`, `is_admin`) e quase todo `utils/helpers.py` não têm chamador. Essas regras estão copiadas inline nas rotas.

## Findings

### [CRITICAL] Ausência total de autenticação e autorização (AP-05)

- **File:** `routes/user_routes.py:185-211`
- **Occurrences:** 21
  - `routes/user_routes.py:210`: `/login` devolve `'fake-jwt-token-' + str(user.id)`. O token é previsível e nunca é validado por nenhuma rota.
  - `routes/user_routes.py:52`, `:71-78`: `POST /users` aceita `role` do body. **Verificado:** um cliente anônimo criou um usuário `admin` (HTTP 201).
  - `routes/user_routes.py:119-122`: `PUT /users/<id>` aceita `role`. **Verificado:** `{"role":"admin"}` em `/users/2` por um cliente anônimo devolveu 200 (escalada de privilégio + IDOR).
  - Rotas não públicas sem guard (19):
    - `routes/task_routes.py`: `:11` GET /tasks, `:65` GET /tasks/<id>, `:85` POST /tasks, `:156` PUT /tasks/<id>, `:225` DELETE /tasks/<id>, `:240` GET /tasks/search, `:273` GET /tasks/stats
    - `routes/user_routes.py`: `:10` GET /users, `:27` GET /users/<id>, `:42` POST /users, `:92` PUT /users/<id>, `:134` DELETE /users/<id>, `:153` GET /users/<id>/tasks
    - `routes/report_routes.py`: `:12` GET /reports/summary, `:103` GET /reports/user/<id>, `:157` GET /categories, `:167` POST /categories, `:190` PUT /categories/<id>, `:211` DELETE /categories/<id>
- **Description:** O projeto não tem nenhum decorator nem middleware de autenticação. O `/login` confere a senha, mas não emite nenhuma credencial verificável.
- **Impact:** Qualquer cliente anônimo consegue:
  - ler email e hash de senha de todos os usuários;
  - apagar qualquer usuário, task ou categoria;
  - criar um administrador ou se promover a administrador.
- **Recommendation:** Aplicar a T-16 a **todas** as 19 rotas.
  - O `/login` passa a emitir um token assinado (`itsdangerous.URLSafeTimedSerializer` com `SECRET_KEY` vindo do env e expiração). A chave `token` continua na resposta.
  - Cada rota recebe o guard da sua classe na matriz abaixo.
  - Em `PUT /users/<id>`, os campos `role` e `active` só podem ser alterados por admin. Usuário comum recebe 403.
  - BC-1 e BC-2 são obrigatórios. (T-16)

Matriz T-16, agrupada por recurso. Todas as escritas num mesmo recurso ficam na mesma classe.

| Recurso | Rota | Classe |
|---|---|---|
| sistema | `GET /`, `GET /health`, `POST /login` | Pública |
| tasks | `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search`, `GET /tasks/stats` | Autenticado |
| tasks | `POST /tasks` | Autenticado |
| tasks | `PUT /tasks/<id>`, `DELETE /tasks/<id>` | Dono (`task.user_id`) ou admin |
| users | `GET /users`, `POST /users` | Admin |
| users | `GET /users/<id>`, `GET /users/<id>/tasks`, `PUT /users/<id>`, `DELETE /users/<id>` | Dono ou admin (alterar `role`/`active` exige admin) |
| reports | `GET /reports/summary` | Admin |
| reports | `GET /reports/user/<id>` | Dono ou admin |
| categories | `GET /categories` | Autenticado |
| categories | `POST /categories`, `PUT /categories/<id>`, `DELETE /categories/<id>` | Admin |

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)

- **File:** `app.py:13`
- **Occurrences:** 6
  - `app.py:13`: `SECRET_KEY` literal.
  - `app.py:34`: `debug=True` combinado com `host='0.0.0.0'`. O debugger do Werkzeug fica exposto na rede, o que permite execução remota de código. A porta também é literal.
  - `app.py:11`: URI do banco literal (é configuração, não segredo).
  - `services/notification_service.py:9-10`: usuário e senha SMTP literais.
  - `seed.py:19`, `:26`, `:33`: senhas dos usuários do seed literais. A senha do admin é `1234`.
- **Description:** Segredos e configuração de ambiente estão fixos no código e commitados.
- **Impact:** Quem lê o repositório consegue:
  - forjar sessão ou assinatura com a `SECRET_KEY`;
  - entrar como admin em qualquer instância populada pelo seed;
  - executar código pelo console do Werkzeug quando a app roda exposta.
- **Recommendation:**
  - Criar `config/settings.py` lendo o env via `python-dotenv`. `SECRET_KEY` é obrigatória: o boot falha se ela faltar. `DEBUG` tem default `false`. `HOST`, `PORT` e `DATABASE_URL` vêm do env.
  - O seed lê `SEED_ADMIN_PASSWORD`, `SEED_USER_PASSWORD` e `SEED_MANAGER_PASSWORD` do env.
  - `.env.example` recebe `CHANGE_ME` e `.env` entra no `.gitignore`.
  - As credenciais SMTP saem junto com a remoção do `NotificationService` (ver AP-14).
  - **Rotacione** a `SECRET_KEY` e a senha SMTP: elas já estão no histórico do git. (T-01)

### [CRITICAL] Hash de senha fraco: MD5 sem salt (AP-04)

- **File:** `models/user.py:29`
- **Occurrences:** 2
  - `models/user.py:29`: `set_password` usa `hashlib.md5(...)` sem salt.
  - `models/user.py:32`: `check_password` compara hashes com `==` (sujeito a timing attack).
- **Description:** As senhas são armazenadas como MD5 hex sem salt.
- **Impact:** O hash vaza na API (ver AP-06). `81dc9bdb52d04dc20036dbd8313ed055` é o MD5 de `1234` e aparece em qualquer rainbow table.
- **Recommendation:**
  - Usar `werkzeug.security.generate_password_hash` e `check_password_hash`.
  - Hashes MD5 já gravados são re-hasheados no próximo login bem-sucedido. Essa migração precisa de aval no GATE.
  - (T-10)

### [CRITICAL] Hash de senha vazado na resposta (AP-06)

- **File:** `models/user.py:21`
- **Occurrences:** 5
  - `models/user.py:21`: `to_dict()` inclui `'password': self.password`.
  - `routes/user_routes.py:33`: `GET /users/<id>`.
  - `routes/user_routes.py:85`: `POST /users`.
  - `routes/user_routes.py:129`: `PUT /users/<id>`.
  - `routes/user_routes.py:209`: `POST /login`, no objeto `user`.
- **Description:** A serialização devolve todos os campos do model, inclusive o hash de senha.
- **Impact:** **Verificado no baseline:** o body de `GET /users/1` contém o hash MD5 da senha do admin.
- **Recommendation:** Criar um serializer com allowlist de campos que exclua `password` (BC-3, obrigatório). (T-10)

### [HIGH] Camada fantasma: regra do model, helpers e service sem consumidor (AP-14)

- **File:** `services/notification_service.py:4`
- **Occurrences:** 26 símbolos
  - `services/notification_service.py:4`: `NotificationService` nunca é importado.
  - `models/task.py:38`: `validate_status`. Copiado inline em `routes/task_routes.py:110`, `:177` e `utils/helpers.py:75`.
  - `models/task.py:45`: `validate_priority`. Copiado em `routes/task_routes.py:113`, `:182` e `utils/helpers.py:84`.
  - `models/task.py:50`: `is_overdue`. Copiado em `routes/task_routes.py:30-39`, `:71-80`, `:283-287`, `routes/user_routes.py:171-180` e `routes/report_routes.py:33-36`, `:132-135`.
  - `models/user.py:34`: `is_admin`. Nenhuma checagem de papel existe hoje.
  - `utils/helpers.py:9`: `format_date`. Importado e não usado em `routes/report_routes.py:7`. Copiado em `models/task.py:34`, `routes/task_routes.py:27`, `routes/user_routes.py:169`.
  - `utils/helpers.py:14`: `calculate_percentage`. Importado e não usado em `routes/report_routes.py:7`. Copiado em `routes/task_routes.py:296` e `routes/report_routes.py:67`, `:151`.
  - `utils/helpers.py:19`: `validate_email`. Copiado em `routes/user_routes.py:61`, `:106`.
  - `utils/helpers.py:25`: `sanitize_string`.
  - `utils/helpers.py:31`: `generate_id`.
  - `utils/helpers.py:36`: `log_action`.
  - `utils/helpers.py:43`: `parse_date`. Aceita também `%d/%m/%Y`, formato que as rotas não aceitam.
  - `utils/helpers.py:52`: `is_valid_color`.
  - `utils/helpers.py:57`: `process_task_data`. Validação paralela e divergente da validação das rotas.
  - `utils/helpers.py:110`: `VALID_STATUSES`. Literal repetido em `routes/task_routes.py:110`, `:177` e `models/task.py:39`.
  - `utils/helpers.py:111`: `VALID_ROLES`. Literal repetido em `routes/user_routes.py:71`, `:120`.
  - `utils/helpers.py:112-113`: `MAX_TITLE_LENGTH` e `MIN_TITLE_LENGTH`. Literais em `routes/task_routes.py:96`, `:99`, `:167`, `:169`.
  - `utils/helpers.py:114`: `MIN_PASSWORD_LENGTH`. Literal em `routes/user_routes.py:64`, `:115`.
  - `utils/helpers.py:115`: `DEFAULT_PRIORITY`. Literal em `routes/task_routes.py:104` e `models/task.py:12`.
  - `utils/helpers.py:116`: `DEFAULT_COLOR`. Literal em `routes/report_routes.py:180` e `models/category.py:10`.
  - `requirements.txt:4`: `marshmallow` nunca é importado.
  - `requirements.txt:5`: `requests` nunca é importado.
  - `requirements.txt:6`: `python-dotenv` nunca é importado.
- **Description:** O código dá a aparência de camadas, mas as regras vivem inline nas rotas. Os métodos e funções que deveriam deter essas regras ficam no arquivo sem nenhuma chamada.
- **Impact:** Cada regra tem 2 a 6 cópias, e elas já divergem: `process_task_data` aceita duas datas e faz `strip` no título, e as rotas não. A próxima mudança de regra (um novo status, por exemplo) vai ser aplicada só em parte das cópias.
- **Recommendation:** Um destino por símbolo.
  - `is_overdue` → ativar.
    - Consumidores: serializer de task (campo `overdue`), `TaskService.stats` e `ReportService`.
    - Somem as cópias em `routes/task_routes.py:30-39`, `:71-80`, `:283-287`, `routes/user_routes.py:171-180` e `routes/report_routes.py:33-36`, `:132-135`.
  - `validate_status` → ativar, exposto como `staticmethod`.
    - Consumidor: `TaskService.create`/`update`.
    - Somem as cópias em `routes/task_routes.py:110`, `:177`.
  - `validate_priority` → ativar, exposto como `staticmethod`.
    - Consumidor: `TaskService.create`/`update`.
    - Somem as cópias em `routes/task_routes.py:113`, `:182`.
  - `is_admin` → ativar.
    - Consumidores: os guards `require_role`/`require_owner_or_admin`, que carregam o `User` do token, e `UserService.update` (alterar role/active).
  - `format_date` → ativar.
    - Consumidores: serializers de task (`due_date`).
    - Somem as cópias em `models/task.py:34`, `routes/task_routes.py:27`, `routes/user_routes.py:169`.
  - `calculate_percentage` → ativar.
    - Consumidores: `TaskService.stats` e `ReportService`.
    - Somem as cópias em `routes/task_routes.py:296` e `routes/report_routes.py:67`, `:151`.
  - `validate_email` → ativar.
    - Consumidor: `UserService.create`/`update`.
    - Somem as cópias em `routes/user_routes.py:61`, `:106`.
  - `VALID_STATUSES` → ativar, movida para o model de task.
    - Consumidores: `Task.validate_status` e as contagens por status do `ReportService`/`TaskService.stats`.
  - `VALID_ROLES` → ativar, movida para o model de user.
    - Consumidor: `UserService`.
    - Somem as cópias em `routes/user_routes.py:71`, `:120`.
  - `MIN_TITLE_LENGTH` e `MAX_TITLE_LENGTH` → ativar.
    - Consumidor: validação de título no `TaskService`.
    - Somem as cópias em `routes/task_routes.py:96`, `:99`, `:167`, `:169`.
  - `MIN_PASSWORD_LENGTH` → ativar, com valor 8 (BC-4).
    - Consumidor: `UserService.create`/`update`.
    - Somem as cópias em `routes/user_routes.py:64`, `:115`.
  - `DEFAULT_PRIORITY` → ativar.
    - Consumidores: `TaskService.create` e o default da coluna.
  - `DEFAULT_COLOR` → ativar.
    - Consumidores: `CategoryService.create` e o default da coluna.
  - `python-dotenv` → ativar.
    - Consumidor: `config/settings.py` (T-01).
  - Remover:
    - `NotificationService`: ativar seria inventar envio de email.
    - `sanitize_string`, `generate_id`, `log_action`.
    - `parse_date`: ativar mudaria os formatos de data aceitos.
    - `is_valid_color`: ativar criaria validação nova.
    - `process_task_data`: duplicata divergente.
    - `marshmallow` e `requests` no `requirements.txt`.
  - (T-04)

### [HIGH] Camada pulada: rotas acessam o ORM diretamente (AP-10)

- **File:** `routes/report_routes.py:15-56`
- **Occurrences:** 77
  - `routes/report_routes.py` (31): 15, 16, 17, 19-22, 24-28, 30, 46, 48, 53, 56, 105, 109, 159, 163, 183, 184, 187, 192, 205, 208, 213, 218, 219, 222
  - `routes/task_routes.py` (26): 14, 42, 51, 67, 117, 122, 147, 148, 152, 158, 188, 195, 218, 222, 227, 232, 233, 237, 247, 251, 275-279, 281
  - `routes/user_routes.py` (20): 12, 29, 35, 67, 81, 82, 88, 94, 109, 128, 131, 136, 140, 142, 145, 146, 150, 155, 159, 197
- **Description:** Os handlers importam `db` e os models e fazem query, commit e rollback no próprio corpo. Não existe camada intermediária: os services ficam no diretório, mas não são usados.
- **Impact:** Nenhuma regra é testável sem subir HTTP e banco real. Trocar a persistência exige editar os 22 handlers.
- **Recommendation:** Criar repositórios por agregado (`TaskRepository`, `UserRepository`, `CategoryRepository`) para o acesso a dados. Criar services (`TaskService`, `UserService`, `CategoryService`, `ReportService`) que recebem os repositórios por construtor. As rotas passam a chamar só os services. (T-04, T-05)

### [HIGH] Regra de negócio na rota / Fat Controller (AP-07)

- **File:** `routes/report_routes.py:12-101`
- **Occurrences:** 11
  - `routes/report_routes.py:12-101`: `summary_report`, 90 linhas de agregação, cálculo de atraso e produtividade.
  - `routes/report_routes.py:103-155`: `user_report`, contagem e taxa de conclusão.
  - `routes/report_routes.py:157-223`: CRUD de categorias registrado no blueprint de relatórios (domínio errado).
  - `routes/task_routes.py:11-63`: `get_tasks`, serialização + atraso + joins manuais.
  - `routes/task_routes.py:85-154`: `create_task`, validação completa inline.
  - `routes/task_routes.py:156-223`: `update_task`, validação duplicada da criação.
  - `routes/task_routes.py:240-271`: `search_tasks`, filtros montados no handler.
  - `routes/task_routes.py:273-299`: `task_stats`.
  - `routes/user_routes.py:42-90`: `create_user`.
  - `routes/user_routes.py:92-132`: `update_user`.
  - `routes/user_routes.py:185-211`: `login`, autenticação no handler.
- **Description:** Os handlers misturam validação, decisão de domínio, query e montagem de resposta no mesmo corpo.
- **Impact:** A regra de atraso, por exemplo, já tem 6 cópias. Os relatórios só podem ser testados via HTTP.
- **Recommendation:**
  - Mover validação e cálculos para services e models.
  - Mover o CRUD de categorias para `routes/category_routes.py`, com os mesmos paths.
  - Handlers ficam finos: parse → service → serializer. (T-04, T-03)

### [HIGH] Erro engolido e sem tratamento centralizado (AP-11)

- **File:** `routes/task_routes.py:62`
- **Occurrences:** 16
  - `except:` pelado em `routes/task_routes.py:62`, `:137`, `:204`, `:236`; `routes/user_routes.py:130`, `:149`; `routes/report_routes.py:186`, `:207`, `:221`; `utils/helpers.py:46`, `:49`, `:88`.
  - `except Exception` + `print(str(e))` em `routes/task_routes.py:151`, `:221`; `routes/user_routes.py:87`; `services/notification_service.py:23`.
  - Não existe nenhum `@app.errorhandler` no projeto.
- **Description:** Todo handler tem o mesmo bloco `try/except → 500`, e `GET /tasks` engole qualquer exceção. Entradas inválidas que não são capturadas viram stack trace 500 (ver AP-16).
- **Impact:** Bugs reais em `GET /tasks` aparecem só como `{"error": "Erro interno"}`, sem log útil. **Verificado:** 5 entradas de tipo errado produziram tracebacks no log e HTTP 500.
- **Recommendation:**
  - Criar exceções de domínio (`ValidationError` 400, `NotFoundError` 404, `ConflictError` 409, `UnauthorizedError` 401, `ForbiddenError` 403).
  - Registrar um `errorhandler` central que responde `{"error": <mensagem>}`, com a mesma chave e as mesmas mensagens de hoje.
  - Registrar um handler genérico que devolve 500 com log via `logging`.
  - Remover os `except:` pelados. (T-07)

### [HIGH] Validação fraca em dados de usuário e senha (AP-16, promovido)

- **File:** `routes/user_routes.py:64`
- **Occurrences:** 4
  - `routes/user_routes.py:64`: o cadastro aceita senha de 4 caracteres.
  - `routes/user_routes.py:115`: a troca de senha aceita 4 caracteres.
  - `routes/user_routes.py:102-103`: `PUT` aceita `name` vazio (o `POST` exige o campo, em `:54-55`). **Verificado:** `{"name":""}` → 200.
  - `routes/user_routes.py:124-125`: `active` é gravado sem checagem de tipo. **Verificado:** `{"active":"no"}` → 500.
- **Description:** A política de senha é trivial, e create e update validam de forma diferente.
- **Impact:** Contas protegidas por senhas como `1234` caem em força bruta imediata. Um `PUT` com tipo errado derruba a requisição com 500.
- **Promoção para HIGH:** o finding atinge o caminho de autenticação e dado pessoal.
- **Recommendation:** Tudo com 400:
  - Aplicar `MIN_PASSWORD_LENGTH = 8` no cadastro e na troca de senha (BC-4).
  - `name` não pode ser vazio no update (BC-5).
  - `active` deve ser `bool` (BC-5).
  - Validação única no `UserService`, usada por create e update. (T-09, T-10)

### [MEDIUM] Validação de tipo ausente → 500 (AP-16)

- **File:** `routes/task_routes.py:113`
- **Occurrences:** 6
  - `routes/task_routes.py:113`: `priority < 1` com string. **Verificado:** 500.
  - `routes/task_routes.py:182`: mesmo problema no `PUT`. **Verificado:** 500.
  - `routes/task_routes.py:96`, `:167`: `len(title)` com valor não-string. **Verificado:** `{"title":5}` → 500.
  - `routes/task_routes.py:261`, `:264`: `int()` sem `try` em query param. **Verificado:** `?priority=x` → 500.
  - `routes/report_routes.py:196-197`: `PUT /categories/<id>` não checa body nulo. **Verificado:** body `null` → 500.
- **Description:** A entrada é usada sem checagem de tipo.
- **Impact:** Erro do cliente aparece como erro do servidor e gera stack trace no log.
- **Recommendation:** Checar tipo nos services e levantar `ValidationError` (400). (BC-6, opcional) (T-09)

### [MEDIUM] N+1 queries (AP-15)

- **File:** `routes/task_routes.py:42`
- **Occurrences:** 5
  - `routes/task_routes.py:42`, `:51`: `GET /tasks` faz 1 + 2N queries (`User.query.get` e `Category.query.get` por task).
  - `routes/user_routes.py:22`: `GET /users` faz 1 + N queries (lazy load de `u.tasks`).
  - `routes/report_routes.py:56`: `/reports/summary` faz 1 + N queries (tasks por usuário), mais 13 `COUNT` separados em `:15-28`.
  - `routes/report_routes.py:163`: `GET /categories` faz 1 + N `COUNT`.
  - `routes/user_routes.py:140-142`: delete das tasks em laço.
- **Description:** Há queries dentro de laço, mesmo com `relationship`/`backref` disponíveis.
- **Impact:** A latência cresce linearmente com o volume. Com 1000 tasks, `GET /tasks` faz 2001 queries.
- **Recommendation:** Usar `joinedload`/`selectinload` para user e category, e `GROUP BY` para as contagens, dentro dos repositórios. (T-08)

### [MEDIUM] Duplicação de serialização e agregação (AP-17)

- **File:** `routes/task_routes.py:17-28`
- **Occurrences:** 4
  - `routes/task_routes.py:17-28`: reimplementa `Task.to_dict` (`models/task.py:23-36`).
  - `routes/user_routes.py:162-169`: serialização parcial de task.
  - `routes/user_routes.py:15-23`: serialização de user reescrita.
  - `routes/task_routes.py:275-279` e `routes/report_routes.py:19-22`: contagem por status repetida.
- **Description:** O mesmo objeto é serializado de formas diferentes em cada rota.
- **Impact:** Um campo novo no model aparece em algumas respostas e não em outras.
- **Recommendation:** Criar serializers em `views/serializers.py` que preservem exatamente as chaves de cada resposta atual, e uma contagem por status única no repositório. (T-04, T-12)

### [MEDIUM] API deprecated em uso (AP-18)

- **File:** `models/task.py:15`
- **Occurrences:** 38
  - `datetime.utcnow()` (22): `models/task.py:15`, `:16`, `:52`; `models/user.py:14`; `models/category.py:11`; `routes/task_routes.py:31`, `:72`, `:215`, `:285`; `routes/user_routes.py:172`; `routes/report_routes.py:35`, `:42`, `:45`, `:71`, `:133`; `services/notification_service.py:35`; `utils/helpers.py:38`; `seed.py:66`, `:67`, `:69`, `:70`, `:74`.
  - `Model.query.get()` (16): `routes/task_routes.py:42`, `:51`, `:67`, `:117`, `:122`, `:158`, `:188`, `:195`, `:227`; `routes/user_routes.py:29`, `:94`, `:136`, `:155`; `routes/report_routes.py:105`, `:192`, `:213`.
- **Description:** `datetime.utcnow()` está deprecated no Python 3.12, que é o runtime. `Query.get()` é legado no SQLAlchemy 2.x, que é a versão instalada. **Verificado:** o seed emite `DeprecationWarning` (`seed.py:66` e seguintes).
- **Impact:** Essas chamadas quebram quando a API for removida.
- **Recommendation:** Usar um helper único `utcnow()` que retorna `datetime.now(timezone.utc).replace(tzinfo=None)`. Ele mantém o datetime naive, então o formato serializado não muda e não há BC. Trocar `Query.get` por `db.session.get(Model, id)`. (T-11)

### [MEDIUM] Configuração e middleware inseguros (AP-19)

- **File:** `app.py:15`
- **Occurrences:** 3
  - `app.py:15`: `CORS(app)` aceita qualquer origem.
  - `routes/user_routes.py:185`: `/login` não tem rate limiting.
  - `routes/task_routes.py:14`: `GET /tasks` faz `all()` sem paginação.
- **Description:** A app não tem restrição de origem nem limite de requisições ou de volume.
- **Impact:** Força bruta ilimitada no login, e o tamanho da resposta cresce sem limite.
- **Recommendation:**
  - Origens do CORS vêm de `CORS_ORIGINS` no env. O default `*` preserva o comportamento atual; restringir em produção.
  - Rate limit e paginação ficam documentados como trabalho futuro, porque exigiriam dependência nova ou mudança de contrato.
  - (T-01)

### [LOW] Magic numbers (AP-20)

- **File:** `routes/report_routes.py:129`
- **Occurrences:** 3
  - `routes/report_routes.py:129`: `t.priority <= 2` significa "alta prioridade".
  - `routes/report_routes.py:45`: `timedelta(days=7)`.
  - `routes/report_routes.py:24-28`: prioridades 1 a 5 mapeadas inline para `critical`…`minimal`.
- **Description:** Valores de domínio sem nome.
- **Impact:** O significado da regra não fica explícito no código.
- **Recommendation:** Usar `HIGH_PRIORITY_MAX`, `RECENT_ACTIVITY_DAYS` e um mapa `PRIORITY_LABELS` no model de task. (T-12)

### [LOW] Ruído de legibilidade (AP-21)

- **File:** `app.py:7`
- **Occurrences:** 5 categorias
  - Imports não usados: `app.py:7` (`os`, `sys`, `json`); `routes/task_routes.py:7` (`json`, `os`, `sys`, `time`); `routes/user_routes.py:6` (`hashlib`, `json`); `routes/report_routes.py:7-8`; `models/task.py:3`; `utils/helpers.py:3-7`.
  - `print` como logging: `routes/task_routes.py:149`, `:153`, `:219`, `:234`; `routes/user_routes.py:83`, `:89`, `:147`.
  - `type(x) == list`: `routes/task_routes.py:141`, `:210`; `utils/helpers.py:103`.
  - `if cond: return True else: return False`: `models/task.py:40-43`, `models/user.py:35-38`.
  - `x = x + 1`: `routes/report_routes.py:37`, `:61`, `:121`, `:123`, `:125`, `:127`, `:130`, `:135`; `routes/task_routes.py:287`.
- **Description:** Código morto e estilo inconsistente.
- **Impact:** Ruído na leitura e no diff.
- **Recommendation:** Remover os imports mortos e trocar `print` por `logging`, `type() ==` por `isinstance` e `x = x + 1` por `+=`. (T-12)

## APIs Deprecated

| Obsoleto | Ocorrências | Equivalente moderno |
|---|---|---|
| `datetime.utcnow()` | `models/task.py:15` e outras (22x, lista no AP-18) | `datetime.now(timezone.utc)` (naive via helper) |
| `Model.query.get(id)` | `routes/task_routes.py:42` e outras (16x) | `db.session.get(Model, id)` |
| `hashlib.md5` para senha | `models/user.py:29`, `:32` (2x) | `werkzeug.security.generate_password_hash` |

## Breaking changes propostos

1. **BC-1 [obrigatório, fecha AP-05]: autenticação por token.**
   - `/login` passa a devolver em `token` um token assinado com expiração, no lugar de `fake-jwt-token-<id>`. A chave é a mesma; o valor muda.
   - As 19 rotas não públicas exigem `Authorization: Bearer <token>`.
   - Sem token: status atual → **401**.
   - Usuário sem permissão segundo a matriz do AP-05: status atual → **403**.
2. **BC-2 [obrigatório, fecha AP-05]: gestão de usuários restrita.**
   - `POST /users` passa a exigir admin. Anônimo: 201 → 401.
   - Em `PUT /users/<id>`, alterar `role` ou `active` exige admin. Dono não-admin: 200 → 403.
3. **BC-3 [obrigatório, fecha AP-06]: chave `password` removida** das respostas de `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login` (`user`).
4. **BC-4 [obrigatório, fecha AP-16 HIGH]: senha mínima de 8 caracteres** em `POST /users` e no `password` de `PUT /users/<id>`.
   - Senha de 4 a 7 caracteres: 201/200 → 400.
   - Login de contas existentes não é afetado.
   - Hashes MD5 existentes são re-hasheados no primeiro login válido (migração de dado: precisa de aval).
5. **BC-5 [obrigatório, fecha AP-16 HIGH]: validação no `PUT /users/<id>`.** `name` vazio: 200 → 400. `active` não-booleano: 500 → 400.
6. **BC-6 [obrigatório, fecha AP-01]: senhas do seed vêm do env** (`SEED_ADMIN_PASSWORD` e similares, ≥ 8 caracteres). A senha `1234` do admin deixa de funcionar. O boot também passa a exigir `SECRET_KEY` no env.
7. **BC-7 [opcional, AP-16 MEDIUM]: tipo inválido** em `priority`/`title` (`POST`/`PUT /tasks`), em query params de `/tasks/search` e body nulo em `PUT /categories/<id>`: 500 → 400.

## Baseline de comportamento

25/25 requisições responderam (22 endpoints, 0 5xx). Nenhuma rota foi excluída do smoke. As rotas destrutivas (`DELETE /tasks/10`, `/categories/4`, `/users/3`) rodam por último, e o seed é reexecutado antes de cada passada.

```
================================
Total: 16 findings
================================
```

## Resultado da refatoração (Fase 3)

| Severidade | Resolvidos | Não resolvidos |
|---|---|---|
| CRITICAL | 4/4 | — |
| HIGH | 5/5 | — |
| MEDIUM | 4/5 | AP-19, residual: o CORS agora vem de `CORS_ORIGINS` (default `*`, que mantém o comportamento atual). Rate limit no `/login` e paginação em `GET /tasks` não foram feitos: exigem dependência nova ou mudança de contrato e não estavam entre os BCs |
| LOW | 2/2 | — |

Breaking changes aplicados: BC-1, BC-2, BC-3, BC-4, BC-5, BC-6 e BC-7. Recusados: nenhum.

Smoke:

- **Anônimo:** 21/21 requisições às 19 rotas da matriz → 401. As 4 públicas (`/`, `/health` e os dois `/login`) ficaram iguais ao baseline.
- **Autenticado como admin:** 25/25 iguais ao baseline. As chaves JSON são iguais, exceto `password` (BC-3).
- **Manual:** 38/38 casos passaram:
  - usuário comum em recurso alheio → 403 em PUT e DELETE (`/tasks`, `/users`), GET (`/users/<id>`, `/users/<id>/tasks`, `/reports/user/<id>`);
  - rotas de admin → 403;
  - autopromoção de `role`/`active` → 403;
  - token adulterado ou `fake-jwt-token-1` → 401;
  - BC-4, BC-5 e BC-7 → 400;
  - login com hash MD5 legado → 200, e o hash é re-gravado em scrypt.
- **N+1** (queries por requisição com seed de 10 tasks): `/tasks` = 2, `/users` = 3, `/categories` = 3, `/reports/summary` = 11. Nenhuma depende de N. Antes eram 1+2N, 1+N, 1+N e 13+N.

Itens mortos (AP-14), `dead-items.sh`: 24/24 OK. As dependências do manifesto (`marshmallow`, `requests`, `python-dotenv`) são verificadas como `dep-remover`/`dep-usar`: o script olha o `requirements.txt` e as linhas de `import`, não a palavra solta. Assim, a menção a `marshmallow` no texto de uma task do seed (`src/seed.py:81`) não conta como uso. Na primeira execução, com essas linhas como `remover`, o script deu FAIL nesse texto de dado: era falso positivo e foi corrigido na skill. O código e o seed não foram alterados.

| Item | Destino | Consumidor(es) / prova |
|---|---|---|
| `models/task.py:is_overdue` | ativado | `routes/serializers.py:25`, `:45`; `services/report_service.py:32`, `:80`; `services/task_service.py:45` |
| `models/task.py:validate_status` | ativado | `services/task_service.py:70`, `:108` |
| `models/task.py:validate_priority` | ativado | `services/task_service.py:72`, `:112` |
| `models/user.py:is_admin` | ativado | `middlewares/auth.py:30`, `:41`; `services/task_service.py:143`; `services/user_service.py:69` |
| `utils/helpers.py:format_date` | ativado | `routes/serializers.py:18`, `:44` |
| `utils/helpers.py:calculate_percentage` | ativado | `services/report_service.py:45`, `:94`; `services/task_service.py:50` |
| `utils/helpers.py:validate_email` | ativado | `services/user_service.py:47`, `:77` |
| `VALID_STATUSES` (→ `models/task.py`) | ativado | `services/report_service.py:55`, `:72`; `services/task_service.py:47` |
| `VALID_ROLES` (→ `models/user.py`) | ativado | `services/user_service.py:52`, `:87` |
| `MIN_TITLE_LENGTH` / `MAX_TITLE_LENGTH` (→ `models/task.py`) | ativado | `services/task_service.py:150`, `:152` |
| `MIN_PASSWORD_LENGTH` (→ `models/user.py`, = 8) | ativado | `services/user_service.py:10`, `:125` |
| `DEFAULT_PRIORITY` (→ `models/task.py`) | ativado | `services/task_service.py:64` |
| `DEFAULT_COLOR` (→ `models/category.py`) | ativado | `services/category_service.py:29` |
| `python-dotenv` (import `dotenv`) | ativado (`dep-usar`) | `config/settings.py:5` |
| `NotificationService`, `sanitize_string`, `generate_id`, `log_action`, `parse_date`, `is_valid_color`, `process_task_data` | removido | — |
| `requests` | removido de `requirements.txt` (`dep-remover`) | — |
| `marshmallow` | removido de `requirements.txt` (`dep-remover`) | — |

Mudanças intencionais registradas:

- Mensagem de data inválida no `PUT /tasks` unificada com a do `POST`: `Formato de data inválido. Use YYYY-MM-DD`.
- Mensagem de senha curta unificada: `Senha deve ter no mínimo 8 caracteres`.
- Erros 500 de commit passam a responder `{"error": "Erro interno"}` pelo handler central. O status continua o mesmo.
- O valor de `token` no `/login` mudou de formato (BC-1).
- `hashlib.md5` continua em um único ponto, `models/user.py:38`, só para verificar hashes legados e migrá-los no login (BC-4 aprovado).
- **Rotacione** a `SECRET_KEY` e a senha SMTP antigas: elas continuam no histórico do git.
