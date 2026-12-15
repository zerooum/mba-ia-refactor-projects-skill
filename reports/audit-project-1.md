```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3 + Flask 3.1.1 (sqlite3 driver cru)
Files:   4 analyzed | 780 lines of code
Routes:  19 endpoints
Date:    2026-12-15
================================
```

## Summary

| Severidade | Findings |
|---|---|
| CRITICAL | 6 |
| HIGH | 7 |
| MEDIUM | 3 |
| LOW | 2 |
| **Total** | **18** |

Nível de organização: **Nível 1 — monolito flat**. `app.py`, `controllers.py`, `models.py` e
`database.py` soltos na raiz; `models.py` mistura SQL, serialização e regra de negócio de 4 domínios;
`app.py` registra rotas **e** executa SQL; `controllers.py:266` consulta o banco direto.

## Findings

### [CRITICAL] Dado sensível vazado na resposta (AP-06)

- **File:** `controllers.py:286-289`
- **Occurrences:** 23
  - `controllers.py:289` — `/health` devolve `secret_key` literal
  - `controllers.py:287-288` — `/health` devolve `db_path` e `debug`
  - `models.py:83` — `get_todos_usuarios` serializa `senha` (`GET /usuarios`)
  - `models.py:99` — `get_usuario_por_id` serializa `senha` (`GET /usuarios/<id>`)
  - `str(e)` no corpo de 500: `controllers.py:12`, `22`, `62`, `96`, `109`, `126`, `134`, `144`, `165`, `186`, `220`, `227`, `235`, `255`, `262`, `292`, `app.py:78`
- **Description:** Segredo de assinatura, senha dos usuários e mensagens internas de exceção vão no corpo HTTP.
- **Impact:** **Verificado em execução.** `GET /usuarios/1` devolve a senha do admin em texto puro; `GET /health`
  (pública) devolve a `SECRET_KEY`, o que permitiria forjar qualquer token emitido com ela;
  `POST /produtos` com `preco:"10"` devolveu 500 com `"'<' not supported between instances of 'str' and 'int'"`.
- **Recommendation:** Serializer de usuário sem `senha`; `/health` sem `secret_key`, `db_path`, `debug` (BC-3);
  500 com mensagem genérica na mesma chave `erro`, detalhe só no log (T-07 + T-10).

### [CRITICAL] SQL Injection por concatenação (AP-02)

- **File:** `models.py:109-111`
- **Occurrences:** 22
  - `models.py:110` — `login_usuario`: `email` e `senha` do body concatenados no `WHERE`
  - `models.py:48-49` — `criar_produto`: `nome`, `descricao`, `categoria` do body
  - `models.py:58-60` — `atualizar_produto`: `nome`, `descricao`, `categoria` do body
  - `models.py:127-128` — `criar_usuario`: `nome`, `email`, `senha` do body
  - `models.py:140` — `criar_pedido`: `item["produto_id"]` do body (aceita string)
  - `models.py:149-150` — `criar_pedido`: `usuario_id` do body (aceita string)
  - `models.py:155` — `criar_pedido`: `item["produto_id"]`
  - `models.py:158-160` — `criar_pedido`: `produto_id`, `quantidade` do body
  - `models.py:164-165` — `criar_pedido`: `quantidade`, `produto_id` do body
  - `models.py:291` — `buscar_produtos`: `termo` (query param `q`) no `LIKE`
  - `models.py:293` — `buscar_produtos`: `categoria` (query param)
  - `models.py:295` — `buscar_produtos`: `preco_min` (convertido a float, concatenado)
  - `models.py:297` — `buscar_produtos`: `preco_max` (convertido a float, concatenado)
  - `models.py:280` — `atualizar_status_pedido`: `novo_status` (hoje filtrado por whitelist no controller) e `pedido_id`
  - `models.py:28` — `get_produto_por_id` (`id` de rota `<int:id>`)
  - `models.py:68` — `deletar_produto`
  - `models.py:92` — `get_usuario_por_id`
  - `models.py:174` — `get_pedidos_usuario`
  - `models.py:188` — `get_pedidos_usuario` (itens)
  - `models.py:192` — `get_pedidos_usuario` (nome do produto)
  - `models.py:220` — `get_todos_pedidos` (itens)
  - `models.py:224` — `get_todos_pedidos` (nome do produto)
- **Description:** Todas as queries de runtime em `models.py` são montadas com `+` e `str()`. Nenhuma usa
  placeholder; só o seed (`database.py:71`, `database.py:81`) usa `?`. As 14 primeiras recebem texto vindo
  da requisição; as demais concatenam inteiros de rota (hoje seguras pelo conversor `<int:>`, mas com o mesmo padrão).
- **Impact:** **Verificado em execução.** `POST /login` com
  `{"email":"admin@loja.com' OR '1'='1","senha":"x' OR '1'='1"}` respondeu 200 e autenticou como `Admin`
  (`tipo: admin`) sem a senha. Qualquer rota de escrita permite alterar/destruir tabelas.
- **Recommendation:** Reescrever as 22 queries com placeholders `?` e tupla de parâmetros, dentro de
  repositórios por agregado (produto, usuário, pedido). `LIKE` recebe `f"%{termo}%"` como parâmetro. (T-02)

### [CRITICAL] Endpoint sensível sem autenticação — ausência total de autenticação (AP-05)

- **File:** `app.py:11-30`
- **Occurrences:** 13 rotas não públicas + login sem credencial
  - `app.py:59-78` — `POST /admin/query` executa SQL arbitrário do body (`cursor.execute(query)`, `app.py:69`)
  - `app.py:47-57` — `POST /admin/reset-db` apaga as 4 tabelas
  - `app.py:14` — `POST /produtos`
  - `app.py:15` — `PUT /produtos/<id>`
  - `app.py:16` — `DELETE /produtos/<id>`
  - `app.py:18` — `GET /usuarios` (lista todos os usuários)
  - `app.py:19` — `GET /usuarios/<id>` (IDOR: qualquer id)
  - `app.py:23` — `POST /pedidos` (cria pedido em nome de qualquer `usuario_id` do body)
  - `app.py:24` — `GET /pedidos` (todos os pedidos)
  - `app.py:25` — `GET /pedidos/usuario/<usuario_id>` (IDOR)
  - `app.py:26` — `PUT /pedidos/<id>/status` (aprovar/cancelar qualquer pedido)
  - `app.py:28` — `GET /relatorios/vendas` (faturamento)
  - `controllers.py:167-186` — `POST /login` valida a senha mas não emite credencial nenhuma
- **Description:** Não existe nenhum guard no projeto (`rg "login_required|token|before_request"` → nenhum).
  `/login` devolve só os dados do usuário; nada é exigido depois.
- **Impact:** Qualquer cliente anônimo lê todos os usuários, muda status de pedidos, altera preços,
  zera o banco (`/admin/reset-db`) ou executa `DROP TABLE` via `/admin/query`.
- **Recommendation:** T-16 — `/login` passa a emitir token assinado com `SECRET_KEY` (chave `token`
  **adicionada** à resposta, aditivo); guard por classe, cobrindo **todas** as rotas:
  - **pública:** `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login`
  - **autenticado + dono-ou-admin:** `GET /usuarios/<id>`, `GET /pedidos/usuario/<usuario_id>`, `POST /pedidos` (`usuario_id` do body tem que ser o do token, salvo admin)
  - **admin:** `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`
  - **remover:** `POST /admin/query` — guard não resolve execução arbitrária (BC-2).

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)

- **File:** `app.py:7`
- **Occurrences:** 5
  - `app.py:7` — `SECRET_KEY` literal
  - `app.py:8` — `DEBUG = True` literal
  - `app.py:88` — `app.run(host="0.0.0.0", port=5000, debug=True)`: debugger Werkzeug exposto na rede
  - `controllers.py:289` — mesma `SECRET_KEY` copiada como literal no `/health`
  - `database.py:76` — senha do usuário admin do seed literal no código
- **Description:** Configuração e credenciais vivem no código; não há leitura de ambiente em lugar nenhum
  (`database.py:2` importa `os` e não usa).
- **Impact:** Quem lê o repositório tem a chave de assinatura e a senha do admin; `debug=True` + `0.0.0.0`
  permite execução de código pelo console do Werkzeug a partir de qualquer host da rede.
- **Recommendation:** `src/config/settings.py` lendo `SECRET_KEY`, `DEBUG` (padrão off), `HOST`, `PORT`,
  `DB_PATH`, `ADMIN_SEED_PASSWORD` de env/`.env`; `.env.example` com `CHANGE_ME`; `.env` já está no
  `.gitignore`. A chave atual foi commitada: rotacionar. (T-01)

### [CRITICAL] Senha em texto puro (AP-04)

- **File:** `models.py:109-111`
- **Occurrences:** 4
  - `database.py:31` — coluna `senha TEXT` guarda o valor cru
  - `database.py:76-82` — seed insere senhas em texto puro
  - `models.py:127-128` — `criar_usuario` grava a senha recebida sem hash
  - `models.py:110` — `login_usuario` compara a senha no `WHERE senha = '...'`
- **Description:** Nenhum hash em nenhum ponto do ciclo de vida da senha.
- **Impact:** Qualquer leitura do banco (ou de `GET /usuarios`, ou de `/admin/query`) entrega todas as senhas utilizáveis.
- **Recommendation:** `werkzeug.security.generate_password_hash` no cadastro e no seed,
  `check_password_hash` no login (busca por email, compara em Python); migração no boot que re-hasheia
  linhas legadas em texto puro. Contrato HTTP inalterado. (T-10)

### [CRITICAL] God File (AP-03)

- **File:** `models.py:1-314`
- **Occurrences:** 3
  - `models.py:1-314` — 4 domínios (produto, usuário, pedido, relatório) + SQL + serialização + regra de negócio (desconto `models.py:256-262`, checagem de estoque `models.py:139-146`)
  - `app.py:1-88` — criação da app, config, registro de rotas e handlers com SQL direto (`app.py:47-78`)
  - `controllers.py:1-292` — HTTP + validação + "notificações" + query direta (`controllers.py:264-274`) para 5 domínios
- **Description:** Nenhuma camada tem responsabilidade única; cada arquivo cruza HTTP, regra e banco.
- **Impact:** Qualquer mudança de regra (ex.: faixa de desconto) exige mexer no arquivo que também monta SQL;
  nada é testável sem Flask + SQLite reais.
- **Recommendation:** Quebrar em `src/` por camada e domínio: `models/` (entidades + regra + repositórios),
  `controllers/` (orquestração), `views/` (blueprints + serializers + validators), `config/`, `infra/`. (T-03)

### [HIGH] Erro sem tratamento centralizado (AP-11)

- **File:** `controllers.py:10-12`
- **Occurrences:** 17
  - `controllers.py:10`, `21`, `60`, `95`, `108`, `125`, `133`, `143`, `164`, `185`, `218`, `226`, `234`, `254`, `261`, `291`, `app.py:77` — mesmo `except Exception as e → 500` copiado
- **Description:** Não há `@app.errorhandler`; cada handler repete o bloco e converte qualquer exceção,
  inclusive erro de validação, em 500.
- **Impact:** **Verificado:** `POST /login` sem `Content-Type` → 500 (`415 Unsupported Media Type` vazado no corpo);
  `GET /produtos/busca?preco_min=abc` → 500. Erro de cliente vira erro de servidor.
- **Recommendation:** Hierarquia de exceções de domínio (`ValidacaoError`→400, `NaoEncontradoError`→404,
  `NaoAutorizadoError`→401, `ProibidoError`→403) + `errorhandler` central; handlers sem `try`. (T-07)

### [HIGH] Validação ausente ou divergente (AP-16) — promovido: toca autenticação e dado pessoal

- **File:** `controllers.py:43-54`
- **Occurrences:** 10
  - `controllers.py:43-46` — `preco < 0` / `estoque < 0` sem checar tipo (string → 500, verificado)
  - `controllers.py:87-90` — mesmo problema no update
  - `controllers.py:72-90` — update não valida tamanho do nome nem categoria (create valida, `controllers.py:47-54`)
  - `controllers.py:118-121` — `float(preco_min)` sem `try` (verificado: 500)
  - `controllers.py:153-158` — email sem validação de formato; senha sem política mínima
  - `controllers.py:160` + `database.py:29` — email duplicado aceito (sem checagem e sem `UNIQUE`; verificado: 201 duas vezes)
  - `controllers.py:195-201` — `usuario_id` e itens sem checagem de tipo
  - `models.py:144-146` — `quantidade` sem checagem de sinal: **verificado**, pedido com `quantidade:-5` respondeu 201 com `total` negativo
  - `controllers.py:169-171` — `dados.get` em `None` quando body não é JSON (500)
  - `controllers.py:239-240` — idem em `atualizar_status_pedido`
- **Description:** Entrada usada sem checagem de tipo/formato; create e update de produto divergem; cadastro
  aceita qualquer senha e email repetido.
- **Impact:** Pedido com quantidade negativa gera faturamento negativo no relatório; email duplicado torna o
  login ambíguo; erros de tipo viram 500.
- **Recommendation:** Validators em `views/validators.py` compartilhados entre create e update; tipo
  numérico, `quantidade` inteiro > 0, email com formato, senha ≥ 8 caracteres, email único (checagem +
  índice `UNIQUE`). Respostas 400 (409 para email duplicado) — BC-4. (T-09 + T-10)

### [HIGH] Regra de negócio no controller / Fat Controller (AP-07)

- **File:** `controllers.py:24-62`
- **Occurrences:** 5
  - `controllers.py:28-54` — validação + lista `categorias_validas` dentro do handler `criar_produto`
  - `controllers.py:72-90` — validação copiada em `atualizar_produto`
  - `controllers.py:208-210` — efeitos colaterais de notificação (email/SMS/push) no handler `criar_pedido`
  - `controllers.py:242-250` — lista de status válidos e regra "aprovado → preparar envio / cancelado → devolver estoque" no handler
  - `controllers.py:157-158` — regra de obrigatoriedade do cadastro no handler
- **Description:** Handlers decidem regra de domínio em vez de só orquestrar.
- **Impact:** Regra só testável via HTTP; create e update já divergiram (AP-16).
- **Recommendation:** Regras para `models/` (constantes de categoria/status, entidade `Pedido`), validação
  para `views/validators.py`, notificações para `infra/notificador.py` chamado pelo controller. (T-04)

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)

- **File:** `models.py:1`
- **Occurrences:** 5
  - `models.py:1` — `from database import get_db` global
  - `controllers.py:3` — idem
  - `app.py:4` — idem
  - `controllers.py:208-210` — notificação hardcoded como `print`, sem ponto de substituição
  - `controllers.py:248-250` — idem
- **Description:** Cada módulo puxa a conexão global e implementa efeito colateral inline.
- **Impact:** Impossível testar controller sem SQLite real; trocar o canal de notificação exige editar o handler.
- **Recommendation:** Repositórios recebem a conexão (`get_db()` do contexto da requisição); notificador
  como módulo de `infra/` injetado/chamado pelo controller. (T-05)

### [HIGH] Camada pulada (AP-10)

- **File:** `app.py:47-78`
- **Occurrences:** 3
  - `app.py:49-55` — `reset_database` executa `DELETE` direto na rota
  - `app.py:66-76` — `executar_query` executa SQL direto na rota
  - `controllers.py:266-274` — `health_check` abre cursor e conta tabelas sem passar pelo model
- **Description:** Rotas/controllers falam com o banco sem passar pela camada de dados.
- **Impact:** Duas portas para o banco; a camada de model não é o único ponto de acesso, então
  parametrização e transação aplicadas nela não cobrem tudo.
- **Recommendation:** `reset` e contagens do health em `models/sistema_repository.py`, chamados via controller;
  `/admin/query` removida (BC-2). (T-04, T-05)

### [HIGH] Estado global mutável (AP-09)

- **File:** `database.py:4-11`
- **Occurrences:** 3
  - `database.py:4` — `db_connection = None` global de módulo
  - `database.py:8` — `global db_connection` reatribuído em runtime
  - `database.py:10` — `check_same_thread=False`: uma conexão compartilhada entre todas as threads do servidor
- **Description:** Singleton de conexão sem isolamento por requisição.
- **Impact:** Requisições concorrentes compartilham o mesmo estado de transação: o `commit()` de uma persiste a
  escrita parcial de outra (agrava AP-12).
- **Recommendation:** Conexão por requisição em `flask.g` com `teardown_appcontext`; schema/seed em função
  de bootstrap chamada uma vez na factory. (T-06, T-13)

### [HIGH] Fluxo multi-escrita sem transação (AP-12)

- **File:** `models.py:133-169`
- **Occurrences:** 2
  - `models.py:139-146` × `models.py:163-166` — estoque lido e decrementado em momentos diferentes, sem lock (race: estoque negativo)
  - `models.py:148-168` — insert do pedido, N inserts de itens e N updates de estoque sem `BEGIN`/`ROLLBACK`; exceção no meio deixa pedido sem itens na conexão compartilhada, que o próximo `commit()` de outra requisição persiste
- **Description:** O checkout é uma sequência de statements soltos sobre uma conexão global.
- **Impact:** Pedido gravado sem itens, ou estoque baixado sem pedido, sob falha ou concorrência.
- **Recommendation:** Envolver o checkout em transação explícita (`with conn:` / `BEGIN IMMEDIATE`) com
  rollback em erro; decremento condicional `UPDATE ... SET estoque = estoque - ? WHERE id = ? AND estoque >= ?`. (T-13)

### [MEDIUM] Duplicação de código (AP-17)

- **File:** `models.py:12-21`
- **Occurrences:** 6
  - `models.py:12-21`, `31-40`, `304-313` — serialização de produto repetida 3×
  - `models.py:79-86`, `95-102` — serialização de usuário repetida 2×
  - `models.py:171-201` × `203-233` — funções idênticas exceto o `WHERE`
  - `controllers.py:28-46` × `72-90` — bloco de validação copiado
- **Description:** Mesma lógica reescrita em vários lugares.
- **Impact:** A remoção de `senha` (AP-06) teria que ser feita em 2 lugares; o update já perdeu validações do create.
- **Recommendation:** Serializers únicos por entidade em `views/serializers.py`; um método de listagem de
  pedidos com filtro opcional; validator compartilhado. (T-04, T-12)

### [MEDIUM] Configuração ou middleware inseguro (AP-19)

- **File:** `app.py:9`
- **Occurrences:** 4
  - `app.py:9` — `CORS(app)` libera qualquer origem
  - `app.py:88` — `host="0.0.0.0"` com debug
  - `controllers.py:167-186` — `/login` sem limite de tentativas
  - `models.py:7`, `75`, `206` — `SELECT *` sem paginação em coleções que crescem
- **Description:** Defaults permissivos de rede e ausência de limites.
- **Impact:** Qualquer site pode chamar a API pelo browser do usuário; força bruta no login sem freio.
- **Recommendation:** Host/porta/debug via env (T-01, coberto por AP-01); origens de CORS via env
  `CORS_ORIGINS` (BC-5, opcional). Rate limit e paginação ficam registrados como residual (exigem
  dependência nova / mudam contrato). (T-01, T-09)

### [MEDIUM] N+1 queries (AP-15)

- **File:** `models.py:171-201`
- **Occurrences:** 3
  - `models.py:177-200` — `get_pedidos_usuario`: 1 + N (itens) + Σitens (nome do produto) queries
  - `models.py:209-232` — `get_todos_pedidos`: idem — `GET /pedidos` = 1 + N + Σitens queries
  - `models.py:239-254` — `relatorio_vendas`: 5 queries onde 1 agregação com `CASE` resolve
- **Description:** Query dentro de laço para itens e nomes de produto.
- **Impact:** `GET /pedidos` cresce linearmente em round-trips com o número de pedidos e itens.
- **Recommendation:** Um `JOIN itens_pedido ⋈ produtos` com `IN (...)` por lote de pedidos; relatório em
  uma query agregada. Chaves do JSON inalteradas. (T-08)

### [LOW] Magic numbers e magic strings (AP-20)

- **File:** `models.py:256-262`
- **Occurrences:** 6
  - `models.py:257-262` — faixas de desconto `10000/0.1`, `5000/0.05`, `1000/0.02`
  - `controllers.py:52` — lista de categorias literal
  - `controllers.py:242` — lista de status literal
  - `models.py:150`, `247`, `250`, `253` — `'pendente'`, `'aprovado'`, `'cancelado'` literais
  - `controllers.py:285` × `app.py:36` — versão `"1.0.0"` duplicada
  - `controllers.py:286` — `"ambiente": "producao"` literal
- **Description:** Valores de domínio sem nome.
- **Impact:** Mudar a faixa de desconto ou adicionar um status exige caçar literais.
- **Recommendation:** `models/constantes.py` com `CATEGORIAS_VALIDAS`, `STATUS_PEDIDO`, `FAIXAS_DESCONTO`, `VERSAO_API`. (T-12)

### [LOW] Ruído de legibilidade (AP-21)

- **File:** `controllers.py:8`
- **Occurrences:** 5 categorias
  - imports não usados: `models.py:2` (`sqlite3`), `database.py:2` (`os`)
  - `print` como logging: `controllers.py:8`, `11`, `57`, `61`, `106`, `161`, `179`, `182`, `208-210`, `219`, `248`, `250`; `app.py:56`, `83-86`
  - nomes `cursor2`/`cursor3`: `models.py:187`, `191`, `219`, `223`
  - `id` sombreando builtin: `models.py:24`, `controllers.py:56`, `controllers.py:160`; `total = total + ...` em `models.py:146`; `not itens or len(itens) == 0` redundante em `controllers.py:200`
  - concatenação `"..." + str(x)` em vez de f-string em todas as mensagens acima
- **Description:** Higiene geral.
- **Impact:** Ruído de log sem nível, sem timestamp; leitura mais lenta.
- **Recommendation:** `logging` com logger por módulo; remover imports mortos; nomes descritivos; f-strings. (T-11, T-12)

## APIs Deprecated

Checagem executada: grep do catálogo Python (nenhum casamento), `python -W error::DeprecationWarning app.py`
(boot limpo, nenhum warning) e `pip list --outdated` (Flask 3.1.1 → 3.1.3, flask-cors 5.0.1 → 6.0.5: atualizações,
não deprecações).

| Obsoleto | Ocorrências | Equivalente moderno |
|---|---|---|
| `"a" + str(b)` como estilo | `controllers.py:8`, `57`, `106`, `208`, `248`, `250`; `models.py:143` (mensagens; as concatenações SQL entram no AP-02) | f-string (tratado em AP-21) |

Nenhuma API deprecated de runtime encontrada.

## Breaking changes propostos

1. **BC-1 [obrigatório — fecha AP-05] — Autenticação por token.** Requisição anônima às 13 rotas não
   públicas listadas no AP-05 passa de 200/201/400/404 para **401**; usuário comum em rota admin ou em
   recurso de outro usuário → **403**. `POST /login` ganha a chave `token` (aditivo, não quebra).
2. **BC-2 [obrigatório — fecha AP-05] — Remoção de `POST /admin/query`.** 200/400 → **404**.
3. **BC-3 [obrigatório — fecha AP-06] — Chaves removidas.** `senha` sai de `GET /usuarios` e
   `GET /usuarios/<id>`; `secret_key`, `db_path` e `debug` saem de `GET /health`. Mensagem de 500 em `erro` vira genérica (chave mantida).
4. **BC-4 [obrigatório — fecha AP-16] — Validação mais estrita.** Entradas hoje aceitas ou que davam 500
   passam a **400**: `preco`/`estoque` não numéricos, `preco_min`/`preco_max` inválidos, `quantidade` ≤ 0 ou
   não inteira, `usuario_id` não inteiro, email sem formato, senha < 8 caracteres, update de produto com nome
   curto/longo ou categoria inválida, body não-JSON em `/login` e `/pedidos/<id>/status`. Email duplicado → **409**.
5. **BC-5 [opcional — AP-19] — CORS restrito.** Origens permitidas passam a vir de `CORS_ORIGINS`
   (padrão: nenhuma origem cruzada). Recusado → CORS segue `*`, AP-19 fica residual.

## Baseline de comportamento

36/36 requisições responderam (19/19 endpoints, zero 5xx), banco recriado do zero antes do smoke.
Nenhuma rota excluída: `DELETE /produtos/10`, `POST /admin/query` e `POST /admin/reset-db` vão no fim do
`rotas.tsv`, nessa ordem.

```
================================
Total: 18 findings
================================
```

## Resultado da refatoração (Fase 3)

| Severidade | Resolvidos | Não resolvidos |
|---|---|---|
| CRITICAL | 6/6 | — |
| HIGH | 7/7 | — |
| MEDIUM | 2/3 | AP-19 — residual: CORS restrito (BC-5) e host/debug via env aplicados; rate limit no `/login` e paginação de `SELECT *` não implementados (exigem dependência nova / mudam o contrato) |
| LOW | 2/2 | — |

Breaking changes aplicados: BC-1, BC-2, BC-3, BC-4, BC-5. Recusados: nenhum.
Smoke anônimo: 22/22 linhas de rotas protegidas → 401 (+2 linhas de `/admin/query` → 404, BC-2); 12/12 públicas = baseline.
Smoke autenticado (admin): 34/36 = baseline; 2 divergências = `/admin/query` → 404 (BC-2).
Matriz dono/alheio testada à mão com token de cliente: recurso próprio = baseline, alheio → 403 (`GET /usuarios/<id>`,
`GET /pedidos/usuario/<id>`, `POST /pedidos`); toda rota admin → 403.

Verificações adicionais em execução: bypass `' OR '1'='1` no login → 401; pedido com `quantidade:-5` → 400;
checkout com falha no meio → 400 e nada persistido (estoque e pedidos inalterados); 10 pedidos concorrentes sobre
estoque 8 → 8×201, 2×400, estoque final 0.

Mudanças intencionais de corpo: `sucesso: false` adicionado a todo 4xx de domínio (aditivo); `token` no `/login`
(aditivo); `senha` fora de `/usuarios*` e `secret_key`/`db_path`/`debug` fora de `/health` (BC-3); 500 com mensagem
genérica `"Erro interno do servidor"`; update de produto agora aplica as mesmas validações do create (BC-4).

Itens mortos (AP-14): sem finding AP-14 — `dead-items.sh` não se aplica.

Ação pendente fora do código: a `SECRET_KEY` antiga e a senha `admin` do seed estavam no código e devem ser
consideradas comprometidas. O valor novo vem do `.env` (não versionado).
