```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js 22) + Express 4.22.1 + sqlite3 5.1.7
Files:   3 analyzed | 180 lines of code
Routes:  3 endpoints
Date:    2026-12-15
================================
```

## Summary

| Severidade | Findings |
|---|---|
| CRITICAL | 5 |
| HIGH | 9 |
| MEDIUM | 3 |
| LOW | 2 |
| **Total** | **19** |

Nível de organização: **Nível 1 — monolito flat.** `src/AppManager.js` concentra conexão, DDL, seed, SQL, regra de negócio e as 3 rotas; `src/utils.js` mistura configuração, cache e "criptografia"; `src/app.js` só faz bootstrap. Não existe nenhuma camada (model/controller/route) separada.

## Findings

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)

- **File:** `src/utils.js:1-7`
- **Occurrences:** 5
  - `src/utils.js:2` — `dbUser` literal
  - `src/utils.js:3` — `dbPass` literal (senha "de produção")
  - `src/utils.js:4` — `paymentGatewayKey` literal com prefixo `pk_live_`
  - `src/utils.js:5-6` — `smtpUser` e `port` literais (configuração sem env)
  - `src/AppManager.js:18` — senha do usuário de seed literal no `INSERT`
- **Description:** Toda a configuração, inclusive a chave live do gateway de pagamento e a senha do banco, está em um objeto literal `config` versionado. Não há leitura de `process.env` em lugar nenhum.
- **Impact:** Qualquer pessoa com acesso ao repositório tem a chave live do gateway e a senha do banco. Segredo commitado exige rotação, não só remoção.
- **Recommendation:** Mover `paymentGatewayKey`, `port` e a senha do seed para variáveis de ambiente lidas em `src/config/`, com `.env.example` contendo `CHANGE_ME` e `.env` no `.gitignore`; falha no boot se `PAYMENT_GATEWAY_KEY` faltar. `dbUser`, `dbPass` e `smtpUser` são removidos (ver AP-14). Rotacionar a chave `pk_live_` fora do código. (T-01)

### [CRITICAL] God Class / God File (AP-03)

- **File:** `src/AppManager.js:4-139`
- **Occurrences:** 2
  - `src/AppManager.js:4-139` — classe `AppManager`: conexão (`:7`), DDL (`:12-16`), seed (`:18-21`), registro de rotas (`:25-138`), regra de pagamento (`:46`), cadastro de usuário (`:66-72`), relatório financeiro (`:80-129`), serialização de resposta (`:60`, `:112-115`)
  - `src/utils.js:1-25` — configuração (`:1-7`), cache global (`:9-15`), hash de senha (`:17-23`) e contador de receita (`:10`) no mesmo módulo
- **Description:** Uma única classe cobre 4 domínios (usuários, cursos/matrículas, pagamentos, auditoria) e todas as camadas; `utils.js` é um saco de responsabilidades sem relação.
- **Impact:** Nenhuma regra é testável sem subir Express e SQLite; qualquer alteração em checkout corre o risco de quebrar relatório e exclusão, porque tudo compartilha `this.db` e o mesmo escopo.
- **Recommendation:** Quebrar em `src/config/`, `src/infra/` (db, schema, seed, logger, password, paymentGateway), `src/models/` (repositórios + regras por entidade), `src/controllers/` e `src/routes/`, com `app.js` só compondo dependências. `utils.js` e `AppManager.js` deixam de existir. (T-03)

### [CRITICAL] Senha com hash caseiro e quebrado (AP-04)

- **File:** `src/utils.js:17-23`
- **Occurrences:** 3
  - `src/utils.js:17-23` — `badCrypto`: repete `base64(pwd).substring(0, 2)` 10000 vezes e corta em 10 chars; sem salt
  - `src/AppManager.js:18` — usuário de seed com senha gravada em texto puro (`pass = '123'`)
  - `src/AppManager.js:68` — senha ausente vira o default `"123456"` antes do hash
- **Description:** O "hash" depende apenas dos 2 primeiros caracteres do base64 da senha, ou seja, ~1,5 byte da senha. **Verificado em execução:** `badCrypto("senhaforte") === badCrypto("se") === "c2c2c2c2c2"` e `badCrypto("123") === badCrypto("12")`.
- **Impact:** Duas senhas quaisquer com o mesmo prefixo colidem; o espaço total de hashes é de poucos milhares de valores — força bruta trivial a partir do dump da tabela `users`. O seed guarda senha em claro.
- **Recommendation:** Substituir `badCrypto` por `crypto.scrypt` com salt aleatório por usuário e comparação com `crypto.timingSafeEqual` (módulo nativo, sem nova dependência), aplicar o hash também no seed (senha vinda de env) e remover o default `"123456"` (a senha passa a ser obrigatória na criação — BC-2). (T-10)

### [CRITICAL] Ausência total de autenticação e autorização (AP-05)

- **File:** `src/AppManager.js:80`
- **Occurrences:** 3
  - `src/AppManager.js:80` — `GET /api/admin/financial-report`: receita e nome de todos os alunos, aberto para anônimos
  - `src/AppManager.js:131-137` — `DELETE /api/users/:id`: qualquer anônimo apaga qualquer usuário (IDOR)
  - `src/AppManager.js:40`, `:73-75` — `POST /api/checkout`: e-mail já cadastrado é matriculado/cobrado sem conferir `pwd` (personificação de usuário existente)
- **Description:** Não existe nenhum guard no projeto, nenhuma rota de login e nenhuma credencial emitida; a tabela `users` nem tem papel (`role`).
- **Impact:** Qualquer cliente HTTP lê o faturamento, apaga contas e compra em nome de outro usuário só sabendo o e-mail.
- **Recommendation:** Emitir e exigir credencial (T-16): nova rota `POST /api/login` (`{eml, pwd}` → `{token}`), `POST /api/checkout` passa a devolver também `token` (chave aditiva), token HMAC assinado com `AUTH_SECRET` de env, coluna `role` em `users` e usuário admin de seed vindo de env. Matriz:

| Rota | Classe |
|---|---|
| `POST /api/checkout` | pública (é o cadastro), mas e-mail existente exige `pwd` correto → 401 |
| `POST /api/login` (nova) | pública |
| `GET /api/admin/financial-report` | admin |
| `DELETE /api/users/:id` | dono-ou-admin |

### [CRITICAL] Dado sensível vazado em log (AP-06)

- **File:** `src/AppManager.js:45`
- **Description:** `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` grava o PAN completo do cartão e a chave live do gateway a cada checkout. **Verificado em execução:** o `boot.log` do baseline contém `Processando cartão 4111222233334444 na chave pk_live_…`.
- **Impact:** Violação direta de PCI-DSS; qualquer agregador de log recebe cartões e a chave do gateway.
- **Recommendation:** Logger central que registra só os 4 últimos dígitos do cartão e nunca a chave; a chamada ao gateway vai para `infra/paymentGateway.js`. (T-07 + T-10)

### [HIGH] Fluxo multi-escrita sem transação e sem integridade referencial (AP-12)

- **File:** `src/AppManager.js:50-61`
- **Occurrences:** 4
  - `src/AppManager.js:69` — `INSERT users` solto antes do pagamento
  - `src/AppManager.js:50`, `:54`, `:57` — `INSERT enrollments` → `INSERT payments` → `INSERT audit_logs` em statements independentes; erro em `:54` deixa matrícula sem pagamento
  - `src/AppManager.js:14-15` — `enrollments` e `payments` sem `FOREIGN KEY`
  - `src/AppManager.js:133-135` — `DELETE FROM users` deixa matrículas e pagamentos órfãos (a própria resposta admite: "as matrículas e pagamentos ficaram sujos no banco")
- **Description:** O checkout faz até 4 escritas relacionadas sem `BEGIN/COMMIT/ROLLBACK`; o schema não tem FK nem cascade.
- **Impact:** Falha no meio do checkout produz aluno matriculado sem pagamento (acesso grátis) ou usuário criado sem matrícula; excluir usuário corrompe o relatório (alunos `Unknown` com valor pago).
- **Recommendation:** Envolver usuário + matrícula + pagamento + auditoria em uma transação no model de checkout; declarar FKs com `ON DELETE CASCADE` e `PRAGMA foreign_keys = ON` (BC-3). (T-13)

### [HIGH] Callback hell e contagem manual de pendências (AP-13)

- **File:** `src/AppManager.js:37-77`
- **Occurrences:** 4
  - `src/AppManager.js:37-77` — checkout com 6 níveis de callback aninhados
  - `src/AppManager.js:26`, `:54`, `:57` — `const self = this` para contornar `function(err)` que precisa de `this.lastID`
  - `src/AppManager.js:86`, `:93`, `:97`, `:117-121` — `coursesPending`/`enrPending` simulando `Promise.all`
  - `src/AppManager.js:83-128` — relatório com 4 níveis de callback; a ordem do JSON depende de qual callback termina primeiro (**verificado:** as duas chamadas do baseline devolveram os cursos em ordens diferentes)
- **Description:** Fluxo assíncrono inteiro feito com callbacks do driver; erro não propaga e a resposta só sai se todos os contadores zerarem.
- **Impact:** Um erro de query no relatório faz a requisição pendurar para sempre (contador nunca zera) ou derrubar o processo; ordem de resposta não determinística.
- **Recommendation:** Promisificar o driver em `infra/db.js` (`run/get/all/transaction` com `async/await`) e reescrever os fluxos como funções `async` sequenciais. (T-14)

### [HIGH] Erros engolidos e sem tratamento centralizado (AP-11)

- **File:** `src/AppManager.js:92-93`
- **Occurrences:** 6
  - `src/AppManager.js:92-93` — `err` ignorado; se a query falhar, `enrollments.length` lança `TypeError` e derruba o processo
  - `src/AppManager.js:104`, `:106` — `err` ignorado nas buscas de usuário e pagamento
  - `src/AppManager.js:57-60` — falha ao gravar auditoria é ignorada e a resposta é 200
  - `src/AppManager.js:133-135` — `err` do `DELETE` ignorado, responde 200 sempre
  - `src/AppManager.js:38` — erro de banco respondido como 404 "Curso não encontrado"
  - `src/app.js:1-14` — nenhum middleware de erro (`app.use((err, req, res, next))`)
- **Description:** Cada callback decide (ou esquece) como responder a erro; não há handler central.
- **Impact:** Falha de banco vira 200 silencioso, 404 enganoso ou crash do processo inteiro.
- **Recommendation:** Middleware central de erro em `src/middlewares/errorHandler.js` (500 genérico, log interno), `asyncHandler` nas rotas, erros de domínio tipados (`NotFoundError`, `ValidationError`…) mapeados para o status atual de cada caso. (T-07)

### [HIGH] Validação ausente em fluxo de pagamento e autenticação (AP-16 — promovido)

- **File:** `src/AppManager.js:35`
- **Occurrences:** 5
  - `src/AppManager.js:35` — só checa presença de `usr`, `eml`, `c_id`, `card`; nenhum tipo/formato
  - `src/AppManager.js:30`, `:40` — `eml` sem validação de formato
  - `src/AppManager.js:33`, `:46` — `card` sem validação (string qualquer; se vier número, `cc.startsWith` lança `TypeError` → crash)
  - `src/AppManager.js:31`, `:68` — `pwd` opcional, sem política mínima (default `"123456"`)
  - `src/AppManager.js:12` — `users.email` sem `UNIQUE`
- **Description:** Promovido de MEDIUM para HIGH porque atinge caminho de pagamento (cartão) e de autenticação (senha) e dado pessoal (e-mail).
- **Impact:** `{"card": 4111}` (número) derruba o processo; contas criadas com senha padrão conhecida; e-mail duplicado possível por corrida.
- **Recommendation:** Validador de checkout em `src/routes/validators.js`: `usr` string não vazia, `eml` formato de e-mail, `c_id` inteiro positivo, `card` 13–19 dígitos, `pwd` ≥ 8 caracteres quando o usuário será criado (BC-2); `UNIQUE` em `users.email`. Todas as ocorrências fecham na Fase 3. (T-09 + T-10)

### [HIGH] Regra de negócio no handler / Fat Controller (AP-07)

- **File:** `src/AppManager.js:28-78`
- **Occurrences:** 3
  - `src/AppManager.js:28-78` — checkout (51 linhas): decide cadastro, cobrança, matrícula e auditoria no handler
  - `src/AppManager.js:46` — regra de aprovação do pagamento (`cc.startsWith("4")`) inline
  - `src/AppManager.js:80-129` — montagem do relatório financeiro e cálculo de receita (`:108-110`) no handler
- **Description:** Toda regra de domínio vive dentro dos handlers HTTP.
- **Impact:** A regra de receita (só `PAID` soma) e a de aprovação só são testáveis subindo HTTP + banco.
- **Recommendation:** Mover para `models/` (checkout, relatório) e `infra/paymentGateway.js`; controllers só traduzem HTTP ↔ model. (T-04)

### [HIGH] Camada pulada — rota consultando o banco (AP-10)

- **File:** `src/AppManager.js:37`
- **Occurrences:** 10
  - `src/AppManager.js:37`, `:40`, `:50`, `:54`, `:57`, `:69` — checkout
  - `src/AppManager.js:83`, `:92`, `:104`, `:106` — relatório
  - `src/AppManager.js:133` — exclusão
- **Description:** Os handlers chamam `this.db.get/run/all` com SQL inline.
- **Impact:** Não há onde trocar o banco ou mockar acesso; SQL espalhado em handlers HTTP.
- **Recommendation:** Repositórios em `src/models/*Model.js` são os únicos a falar SQL. (T-04, T-05)

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)

- **File:** `src/AppManager.js:7`
- **Occurrences:** 3
  - `src/AppManager.js:7` — `new sqlite3.Database(':memory:')` dentro do construtor
  - `src/AppManager.js:45-46` — "gateway de pagamento" inline no handler, sem abstração
  - `src/app.js:8` — `new AppManager()` sem parâmetros; não há como passar outro db/gateway
- **Description:** Dependências de infraestrutura são criadas dentro de quem as usa.
- **Impact:** Impossível testar checkout sem SQLite real ou trocar o gateway por um real/fake.
- **Recommendation:** `app.js` cria db e gateway e injeta nos models/controllers via factories (`createXController({ model, gateway })`). (T-05)

### [HIGH] Estado global mutável (AP-09)

- **File:** `src/utils.js:9-15`
- **Occurrences:** 2
  - `src/utils.js:9`, `:14` — `globalCache = {}` sem limite nem TTL, escrito a cada checkout (`src/AppManager.js:59`) e nunca lido
  - `src/utils.js:10`, `:25` — `totalRevenue` exportado por valor em CommonJS (mutação nunca se propagaria)
- **Description:** Estado de módulo mutável compartilhado entre requisições.
- **Impact:** Vazamento de memória proporcional ao número de usuários que compram; contador de receita que sempre lê 0.
- **Recommendation:** Remover ambos (são itens mortos — ver AP-14); nenhum estado de requisição em escopo de módulo. (T-06)

### [HIGH] Itens mortos / camada fantasma em utils (AP-14)

- **File:** `src/utils.js:1-25`
- **Occurrences:** 6
  - `src/utils.js:2` — `config.dbUser`: nunca lido (SQLite em memória não autentica)
  - `src/utils.js:3` — `config.dbPass`: nunca lido
  - `src/utils.js:5` — `config.smtpUser`: nunca lido (não há envio de e-mail)
  - `src/utils.js:10` — `totalRevenue`: importado em `src/AppManager.js:2` e nunca usado; a receita é recalculada inline em `src/AppManager.js:108-110`
  - `src/utils.js:9` — `globalCache`: exportado, escrito e nunca lido
  - `src/utils.js:12-15` — `logAndCache`: mistura log com escrita no cache morto
- **Description:** `utils.js` dá a ilusão de módulo de serviços compartilhados, mas metade do que exporta não tem consumidor.
- **Impact:** Segredos sem uso continuam versionados; leitor assume que `totalRevenue` é a fonte da receita quando o valor real é calculado em outro lugar.
- **Recommendation:** Destino por item:
  - `dbUser` → **remover**
  - `dbPass` → **remover**
  - `smtpUser` → **remover**
  - `totalRevenue` → **remover** (a regra de receita passa a viver só em `models/financialReportModel.js`; a cópia inline `src/AppManager.js:108-110` some junto com o handler)
  - `globalCache` → **remover**
  - `logAndCache` → **remover** (o log vira `logger.info` em `infra/logger.js`; o cache era só escrita)
  (T-04 / remoção)

### [MEDIUM] N+1 queries no relatório financeiro (AP-15)

- **File:** `src/AppManager.js:83-106`
- **Occurrences:** 3
  - `src/AppManager.js:92` — 1 query de matrículas por curso
  - `src/AppManager.js:104` — 1 query de usuário por matrícula
  - `src/AppManager.js:106` — 1 query de pagamento por matrícula
- **Description:** `GET /api/admin/financial-report` = 1 + C + 2E queries (C cursos, E matrículas).
- **Impact:** Com 100 cursos e 10 mil matrículas, ~20 mil queries por chamada.
- **Recommendation:** Uma query com `LEFT JOIN` courses → enrollments → users → payments ordenada por curso/matrícula, agregação em memória no model, mantendo as chaves `course`, `revenue`, `students[].student`, `students[].paid`. (T-08)

### [MEDIUM] API deprecated / estilo obsoleto (AP-18)

- **File:** `src/AppManager.js:37`
- **Occurrences:** 2
  - `src/AppManager.js:37-133` — driver `sqlite3` em callback (`db.get/run/all(sql, params, cb)`) em todas as queries
  - `src/AppManager.js:29-33`, `:52`, `:68`, `:81`, `:86`, `:90`, `:132`; `src/utils.js:9-10` — `let` para valores nunca reatribuídos
- **Description:** Ver tabela abaixo. Boot com `node --pending-deprecation --throw-deprecation` não emitiu nenhum `DEP0xxx`; `npm audit` aponta vulnerabilidades transitivas (`body-parser <=1.20.8` high, `brace-expansion` high) com correção por `npm audit fix` (express 4.22.3).
- **Impact:** Callback API é a causa direta do AP-13; dependências transitivas vulneráveis a DoS.
- **Recommendation:** `util.promisify`/wrapper async no driver, `const` por padrão, `npm audit fix` sem `--force` (mantém express 4). (T-11)

### [MEDIUM] Configuração e middleware inseguros (AP-19)

- **File:** `src/app.js:6`
- **Occurrences:** 4
  - `src/app.js:5-6` — sem headers de segurança (`X-Content-Type-Options`, `X-Frame-Options`) e `x-powered-by` exposto
  - `src/AppManager.js:28` — `POST /api/checkout` (tentativa de pagamento e criação de conta) sem rate limit
  - `src/AppManager.js:83` — `SELECT * FROM courses` sem paginação
  - `src/app.js:12` / `src/utils.js:6` — porta fixa, sem env
- **Description:** Nenhuma proteção de borda.
- **Impact:** Teste de cartões (card testing) e brute force de senha no checkout sem limite; fingerprint do framework.
- **Recommendation:** Middleware de headers de segurança + `app.disable('x-powered-by')`, rate limit em memória no checkout/login (BC-4, opcional), `express.json({ limit })` explícito, porta via env. Paginação do relatório fica fora (mudaria o contrato e o relatório é agregado por curso). (T-01, T-09)

### [LOW] Magic numbers e strings (AP-20)

- **File:** `src/AppManager.js:46`
- **Occurrences:** 4
  - `src/AppManager.js:46` — prefixo `"4"` como regra de aprovação
  - `src/AppManager.js:21`, `:46`, `:48`, `:108` — status `'PAID'`/`'DENIED'` literais
  - `src/AppManager.js:68` — `"123456"`
  - `src/utils.js:19` — `10000` rounds
- **Description:** Regras e estados sem constante nomeada.
- **Impact:** Mudar o status de pagamento exige caçar strings em vários pontos.
- **Recommendation:** `models/constants.js` com `PAYMENT_STATUS` e regra de aprovação no gateway. (T-12)

### [LOW] Ruído de legibilidade (AP-21)

- **File:** `src/AppManager.js:29-33`
- **Occurrences:** 5
  - `src/AppManager.js:29-33` — nomes de 1–3 letras (`u`, `e`, `p`, `cid`, `cc`) em código de pagamento
  - `src/AppManager.js:45`, `src/utils.js:13`, `src/app.js:13` — `console.log` como logging
  - `src/AppManager.js:2` — import `totalRevenue` não usado
  - `src/app.js:13` — mensagem "Frankenstein LMS"; `package.json` com `name` `desafio-arquitetura-ia-boilerplate`
  - Idioma misturado: chaves JSON em inglês, mensagens em português (mantidas — são contrato)
- **Description:** Nomes opacos e logging ad hoc.
- **Impact:** Leitura lenta e propensa a erro no fluxo de pagamento.
- **Recommendation:** Nomes descritivos, logger central, remover import morto. (T-11, T-12)

## APIs Deprecated

| Obsoleto | Ocorrências | Equivalente moderno |
|---|---|---|
| driver em callback (`db.all(sql, cb)`) | `src/AppManager.js:37-133` (11x) | wrapper `async/await` sobre `sqlite3` |
| `let` para valor nunca reatribuído | `src/AppManager.js:29-33,52,68,81,90,132`, `src/utils.js:9-10` | `const` |
| `body-parser <=1.20.8` (transitiva do express 4.22.1) | `package-lock.json` | `npm audit fix` → express 4.22.3 |

Boot com `--pending-deprecation --throw-deprecation`: nenhum `DEP0xxx`.

## Breaking changes propostos

1. **BC-1 [obrigatório — fecha AP-05] — Autenticação e autorização.**
   - `GET /api/admin/financial-report`: anônimo 200 → 401; usuário não admin → 403; admin → 200.
   - `DELETE /api/users/:id`: anônimo 200 → 401; outro usuário (não admin) → 403; dono ou admin → 200.
   - `POST /api/checkout` com e-mail já cadastrado e `pwd` incorreto/ausente: 200 → 401.
   - Aditivo (não quebra): nova rota `POST /api/login`; `token` novo na resposta 200 do checkout; coluna `role` em `users`; usuário admin de seed (`ADMIN_EMAIL`/`ADMIN_SEED_PASSWORD` via env).
2. **BC-2 [obrigatório — fecha AP-16 e AP-04] — Validação do checkout.** `eml` fora do formato, `card` fora de 13–19 dígitos, `c_id` não inteiro → 400 (antes 200 ou crash). Criação de usuário novo sem `pwd` ou com `pwd` < 8 caracteres → 400 (antes: default `"123456"` e 200). Mensagens de erro continuam texto puro.
3. **BC-3 [obrigatório — fecha AP-12] — Exclusão em cascata.** `DELETE /api/users/:id` passa a remover matrículas e pagamentos do usuário (FK `ON DELETE CASCADE`); status 200 mantido, texto da resposta muda de "Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco." para "Usuário deletado". O relatório deixa de exibir alunos `Unknown`.
4. **BC-4 [opcional — AP-19] — Rate limit.** `POST /api/checkout` e `POST /api/login` passam a responder 429 após N tentativas por IP/minuto.

## Baseline de comportamento

8/8 requisições responderam (3 endpoints): `GET report` 200 · checkout novo usuário 200 · checkout usuário existente 200 · checkout cartão recusado 400 · checkout curso inexistente 404 · checkout sem campos 400 · `GET report` 200 · `DELETE /api/users/1` 200. Nenhuma rota excluída; o `DELETE` roda por último porque apaga o usuário de seed.

```
================================
Total: 19 findings
================================
```

## Resultado da refatoração (Fase 3)

| Severidade | Resolvidos | Não resolvidos |
|---|---|---|
| CRITICAL | 5/5 | — |
| HIGH | 9/9 | — |
| MEDIUM | 2/3 | AP-19 — residual: `SELECT` do relatório sem paginação (paginar mudaria o contrato de um relatório agregado por curso); headers, body limit, porta via env e rate limit (BC-4) aplicados |
| LOW | 2/2 | — |

Breaking changes aplicados: BC-1, BC-2, BC-3, BC-4. Recusados: nenhum.
Smoke anônimo: 3/3 requisições às rotas sensíveis → 401 (`GET /api/admin/financial-report` ×2, `DELETE /api/users/1`); demais 5/5 = baseline. Smoke autenticado (admin): 8/8 = baseline.
Teste manual: token de aluno → relatório 403, `DELETE` de outro usuário 403, `DELETE` próprio 200; checkout com e-mail existente e senha errada/ausente 401; senha com mesmo prefixo (colisão do `badCrypto`) 401; validações → 400; 21ª tentativa de login/min → 429; falha no meio da transação → rollback completo; `DELETE` de usuário remove matrículas e pagamentos.

Itens mortos (AP-14) — `dead-items.sh`: 6/6 OK

| Item | Destino | Consumidor(es) / prova |
|---|---|---|
| `utils.js:dbUser` | removido | — |
| `utils.js:dbPass` | removido | — |
| `utils.js:smtpUser` | removido | — |
| `utils.js:totalRevenue` | removido | receita calculada só em `src/models/financialReportModel.js` via `isPaid` |
| `utils.js:globalCache` | removido | — |
| `utils.js:logAndCache` | removido | log via `src/infra/logger.js` |

Decisões registradas:
- Onda 0 sem `git mv`: o código já estava em `src/`.
- Checkout cobra antes de gravar; usuário novo + matrícula + pagamento + auditoria em uma transação. Pagamento recusado não deixa mais usuário criado sem matrícula.
- Relatório: 1 query com `LEFT JOIN`, ordem determinística (curso, matrícula); mesmas chaves (`course`, `revenue`, `students[].student`, `students[].paid`).
- Erros continuam em texto puro; 500 genérico (`Erro interno`) com detalhe só no log.
- `npm audit fix` (sem `--force`): express 4.22.3 corrige `body-parser`/`qs`. Restam vulnerabilidades em `tar`/`node-gyp`, cadeia de build do `sqlite3` 5 — correção exige `sqlite3` 6 (major), fora do escopo.
- A chave `pk_live_…`, que estava commitada, precisa ser rotacionada no gateway: tirar do código não a apaga do histórico do git.
