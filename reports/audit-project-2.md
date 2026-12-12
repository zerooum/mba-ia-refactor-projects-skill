```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js 22) + Express 4.22.1 + sqlite3 5.1.7
Files:   3 analyzed | 180 lines of code
Routes:  3 endpoints
Date:    2026-12-12
================================
```

## Summary

| Severidade | Findings |
|---|---|
| CRITICAL | 6 |
| HIGH | 7 |
| MEDIUM | 2 |
| LOW | 2 |
| **Total** | **17** |

Nível de organização: **Nível 1 — monolito flat**. `src/AppManager.js` concentra conexão, DDL, seed,
registro das 3 rotas e toda a regra de negócio; `src/utils.js` mistura configuração, cache global e
"criptografia". Não há diretórios de camada.

Domínio real (pelo schema): **LMS de venda de cursos** — `users`, `courses`, `enrollments`, `payments`,
`audit_logs`. O nome "ecommerce" no diretório não descreve o domínio.

## Findings

### [CRITICAL] Credenciais e segredos hardcoded (AP-01)

- **File:** `src/utils.js:1-7`
- **Occurrences:** 6
  - `src/utils.js:2` — `dbUser` literal
  - `src/utils.js:3` — `dbPass` literal com cara de senha de produção
  - `src/utils.js:4` — `paymentGatewayKey` literal com prefixo `pk_live_` (chave de produção)
  - `src/utils.js:5` — `smtpUser` literal
  - `src/utils.js:6` — `port` literal (sem leitura de env)
  - `src/AppManager.js:18` — usuário seed criado com senha literal no SQL
- **Description:** Toda a configuração vive num objeto literal `config` versionado. Não há nenhuma
  leitura de `process.env` no projeto.
- **Impact:** Quem lê o repositório tem a chave do gateway de pagamento e a senha do banco. Segredo
  commitado é segredo vazado: removê-lo do código não basta, a chave precisa ser rotacionada.
- **Recommendation:** Mover todos os valores para variáveis de ambiente lidas em `src/config/`, com
  `.env.example` contendo `CHANGE_ME` e `.env` no `.gitignore`. A senha do seed vem de
  `ADMIN_SEED_PASSWORD` (env) e é armazenada com hash. Remover `dbUser`/`dbPass`/`smtpUser`, que não são
  usados por nenhum módulo (SQLite em memória não autentica). (T-01)

### [CRITICAL] Endpoint sensível sem autenticação ou autorização (AP-05)

- **File:** `src/AppManager.js:80`
- **Occurrences:** 3
  - `src/AppManager.js:80` — `GET /api/admin/financial-report`: rota "admin" aberta; devolve nome de
    todos os alunos e o faturamento por curso
  - `src/AppManager.js:131-137` — `DELETE /api/users/:id`: qualquer anônimo apaga qualquer usuário (IDOR);
    responde 200 mesmo para id inexistente
  - projeto inteiro — **zero guards**: não existe rota de login nem emissão de credencial, e a tabela
    `users` (`src/AppManager.js:12`) não tem papel (`role`)
- **Description:** Ausência total de autenticação. Nenhum middleware verifica identidade; a palavra
  "admin" no path é só nome.
- **Impact:** **Verificado em execução.** `GET /api/admin/financial-report` anônimo → 200 com dados
  pessoais e financeiros; `DELETE /api/users/999` anônimo → 200.
- **Recommendation:** T-16 cobrindo todas as rotas, pela matriz:
  `POST /api/checkout` → **pública** (é o fluxo de compra e cria a conta);
  `POST /api/login` (nova, aditiva) → **pública**, emite token assinado (HMAC, segredo em `JWT_SECRET`);
  `GET /api/admin/financial-report` → **admin**;
  `DELETE /api/users/:id` → **dono-ou-admin**.
  Coluna `role` em `users`; o usuário seed (id 1) vira `admin` com senha vinda de env. Ver BC-1. (T-16)

### [CRITICAL] Senha com hash caseiro e quebrado (AP-04)

- **File:** `src/utils.js:17-23`
- **Occurrences:** 3
  - `src/utils.js:17-23` — `badCrypto`: base64 dos 2 primeiros caracteres, repetido em loop e cortado em 10
  - `src/AppManager.js:68` — `badCrypto(p || "123456")` usado no cadastro do checkout
  - `src/AppManager.js:18` — senha do seed gravada em texto puro, sem passar nem pelo `badCrypto`
- **Description:** `badCrypto` não é hash: é base64 (reversível) dos 2 primeiros caracteres da senha,
  sem salt. O loop de 10000 iterações só repete a mesma substring.
- **Impact:** **Verificado em execução.** `badCrypto('senhaforte')`, `badCrypto('se')` e
  `badCrypto('sa')` produzem o mesmo valor. Toda senha que começa com o mesmo caractere (e mesma faixa do
  segundo) colide: conhecer 1–2 caracteres basta.
- **Recommendation:** Substituir por `crypto.scrypt` nativo com salt aleatório por usuário e comparação
  com `crypto.timingSafeEqual`, em `src/infra/password.js`. Seed passa a gravar hash. (T-10)

### [CRITICAL] Requisição anônima derruba o processo — erro não tratado em callback (AP-11)

- **File:** `src/AppManager.js:46`
- **Occurrences:** 7
  - `src/AppManager.js:46` — `cc.startsWith("4")` sem checagem de tipo: `card` numérico lança `TypeError`
    dentro do callback do sqlite e mata o processo
  - `src/AppManager.js:92-93` — `err` ignorado e `enrollments.length` lido de `undefined` em caso de erro: crash
  - `src/AppManager.js:104`, `src/AppManager.js:106` — `err` ignorado; a contagem `enrPending` segue com dado faltando
  - `src/AppManager.js:57` — `err` do insert de auditoria ignorado; responde 200 mesmo assim
  - `src/AppManager.js:133-135` — `err` do `DELETE` ignorado; responde 200 sempre
  - `src/AppManager.js:38` — erro de banco mascarado como 404 "Curso não encontrado"
  - `src/app.js:5-10` — nenhum middleware de erro central (`app.use((err, req, res, next) => ...)`)
- **Description:** Erros de callback são ignorados ou não capturados; exceção lançada dentro de callback
  do driver não passa pelo Express e derruba o Node. Promovido de HIGH para CRITICAL porque impede o
  funcionamento da aplicação inteira.
- **Impact:** **Verificado em execução.** `POST /api/checkout` com `"card": 4111` (número em vez de
  string) → conexão cai (`000`) e o log mostra `TypeError: cc.startsWith is not a function`; o processo
  termina. Um único request anônimo tira a API do ar.
- **Recommendation:** Migrar o acesso a dados para Promises (`async/await`) para que toda exceção
  chegue ao Express; `asyncHandler` nas rotas + middleware de erro central que responde 500 genérico e
  loga o detalhe; validação de tipo do `card` (ver AP-16). Todas as 7 ocorrências. (T-07, T-14)

### [CRITICAL] Número de cartão e chave do gateway em log (AP-06)

- **File:** `src/AppManager.js:45`
- **Description:** `console.log` imprime o PAN completo (`cc`) e `config.paymentGatewayKey` a cada checkout.
- **Impact:** **Verificado em execução:** o `boot.log` do baseline contém o cartão completo e a chave
  `pk_live_*`. Log com PAN é violação de PCI-DSS; qualquer agregador de log vira vazamento da chave.
- **Recommendation:** Remover o log do PAN e da chave; logar no máximo os 4 últimos dígitos via logger
  central. (T-07, T-10)

### [CRITICAL] God Class (AP-03)

- **File:** `src/AppManager.js:4-139`
- **Occurrences:** 2
  - `src/AppManager.js:4-139` — `AppManager`: conexão (`:7`), DDL (`:12-16`), seed (`:18-21`), registro de
    rotas (`:28`, `:80`, `:131`), regra de pagamento (`:46`), agregação do relatório (`:108-115`) e
    serialização (`:60`, `:112`)
  - `src/utils.js:1-25` — mistura configuração, cache global e "criptografia" num módulo só
- **Description:** Uma classe faz o trabalho das três camadas para três domínios (checkout, relatório
  financeiro, usuários).
- **Impact:** Nada é testável sem subir HTTP + banco; qualquer mudança em uma rota mexe no arquivo que
  contém todas as outras.
- **Recommendation:** Desmontar em `src/config`, `src/infra` (db, schema, seed, password, logger,
  paymentGateway), `src/models` (repositórios por tabela + regras), `src/controllers`, `src/routes`,
  `src/middlewares`. (T-03)

### [HIGH] Regra de negócio dentro do handler HTTP / Fat Controller (AP-07)

- **File:** `src/AppManager.js:28-78`
- **Occurrences:** 3
  - `src/AppManager.js:28-78` — handler de checkout com ~50 linhas: validação, busca de curso, cadastro
    de usuário, decisão de pagamento, matrícula, pagamento, auditoria
  - `src/AppManager.js:46` — regra de aprovação do gateway (`cc.startsWith("4")`) dentro do handler
  - `src/AppManager.js:80-129` — agregação do relatório (soma de `revenue` só para `PAID`, lista de
    alunos) dentro do handler
- **Description:** Toda decisão de domínio está no corpo da rota.
- **Impact:** A regra de faturamento e a de aprovação de pagamento só são testáveis via HTTP, e o
  gateway "fake" não pode ser trocado pelo real sem editar a rota.
- **Recommendation:** Extrair `checkoutService`/model de checkout, `financialReportModel` e
  `paymentGateway` (`src/infra/paymentGateway.js`); controllers só traduzem HTTP ↔ domínio. Mesma regra,
  mesmos resultados. (T-04)

### [HIGH] Fluxo multi-escrita sem transação (AP-12)

- **File:** `src/AppManager.js:50-71`
- **Occurrences:** 4
  - `src/AppManager.js:69` — `INSERT INTO users` executado **antes** da decisão de pagamento: checkout
    recusado deixa usuário criado
  - `src/AppManager.js:50` — `INSERT INTO enrollments` solto
  - `src/AppManager.js:54` — `INSERT INTO payments` solto: falha aqui deixa matrícula sem pagamento
  - `src/AppManager.js:57` — `INSERT INTO audit_logs` solto
- **Description:** Quatro escritas relacionadas sem `BEGIN`/`COMMIT`/`ROLLBACK`.
- **Impact:** Erro no meio do fluxo deixa matrícula sem pagamento (acesso ao curso sem cobrança) ou
  usuário órfão de compra recusada.
- **Recommendation:** Envolver usuário + matrícula + pagamento + auditoria numa transação única
  (`BEGIN IMMEDIATE … COMMIT`, `ROLLBACK` em erro ou pagamento recusado). (T-13)

### [HIGH] Validação de entrada ausente no caminho de cadastro e pagamento (AP-16)

- **File:** `src/AppManager.js:35`
- **Occurrences:** 5
  - `src/AppManager.js:68` — senha opcional com default `"123456"`: conta criada sem senha escolhida
  - `src/AppManager.js:35` — sem política mínima de senha
  - `src/AppManager.js:35` — `eml` sem validação de formato
  - `src/AppManager.js:35` — `c_id` e `card` sem checagem de tipo/formato (`card` numérico derruba o processo, ver AP-11)
  - `src/AppManager.js:12` — `users.email` sem `UNIQUE`; a deduplicação depende só do check-then-insert em `:40`/`:69`
- **Description:** O handler só checa presença de 4 campos. Promovido de MEDIUM para HIGH: atinge
  cadastro de credencial e pagamento.
- **Impact:** **Verificado em execução:** `eml: "nao-e-email"` → 200 e conta criada. Toda conta criada
  sem `pwd` tem a mesma senha conhecida.
- **Recommendation:** Validador em `src/middlewares/validate.js` + regras em model: `eml` com formato de
  email; `pwd` obrigatório e ≥ 8 caracteres **quando o checkout cria conta nova**; `c_id` inteiro
  positivo; `card` string de 13–19 dígitos; `UNIQUE` em `users.email`. Ver BC-2. (T-09, T-10)

### [HIGH] Callback hell e contagem manual de pendências (AP-13)

- **File:** `src/AppManager.js:37-77`
- **Occurrences:** 3
  - `src/AppManager.js:37-77` — 5 níveis de callback no checkout (`:37` → `:40` → `:50` → `:54` → `:57`)
  - `src/AppManager.js:86-121` — `coursesPending--`/`enrPending--` simulando `Promise.all`
  - `src/AppManager.js:26` — `const self = this` contornando `function(err)` que precisa de `this.lastID`
- **Description:** Fluxo assíncrono controlado à mão.
- **Impact:** Erro em qualquer callback interno do relatório deixa o contador sem zerar e a requisição
  pendurada; ordem dos cursos no relatório depende da ordem de chegada dos callbacks.
- **Recommendation:** Promisificar o driver (`src/infra/db.js` com `run/get/all` async) e reescrever os
  fluxos com `async/await`, preservando a ordem dos cursos por `id`. (T-14)

### [HIGH] Configuração e middleware inseguros no caminho de pagamento (AP-19)

- **File:** `src/app.js:5-6`
- **Occurrences:** 3
  - `src/AppManager.js:28` — `POST /api/checkout` sem rate limit: permite card testing automatizado
  - `src/app.js:5` — header `X-Powered-By: Express` exposto (verificado na resposta) e nenhum header de segurança
  - `src/app.js:12` — porta fixa vinda de literal, sem env
- **Description:** Promovido de MEDIUM para HIGH: o endpoint sem limite processa cartão.
- **Impact:** Um atacante testa milhares de números de cartão contra o gateway sem barreira.
- **Recommendation:** Rate limit em memória por IP para `POST /api/checkout` e `POST /api/login`
  (limites via env); `app.disable('x-powered-by')` + headers básicos (`X-Content-Type-Options`,
  `X-Frame-Options`); `PORT` via env. Ver BC-3. (T-01, T-09)

### [HIGH] Estado global mutável (AP-09)

- **File:** `src/utils.js:9-10`
- **Occurrences:** 3
  - `src/utils.js:9`, `src/utils.js:14` — `globalCache` sem limite nem TTL, escrito a cada checkout e nunca lido (memory leak)
  - `src/utils.js:10`, `src/utils.js:25` — `totalRevenue` exportado por valor; nunca atualizado nem lido (`src/AppManager.js:2` importa e não usa)
  - `src/AppManager.js:7` — conexão única criada no construtor da God Class
- **Description:** Estado de módulo mutável sem dono.
- **Impact:** Memória cresce a cada checkout sem limite; `totalRevenue` dá a falsa impressão de um
  contador funcional.
- **Recommendation:** Cache com limite de tamanho e TTL em `src/infra/cache.js` (mesmo uso: grava o último
  checkout por usuário); remover `totalRevenue`; conexão criada em `src/infra/db.js` e injetada. (T-06, T-13)

### [HIGH] Acoplamento forte sem injeção de dependência (AP-08)

- **File:** `src/AppManager.js:7`
- **Occurrences:** 2
  - `src/AppManager.js:7` — `new sqlite3.Database(':memory:')` dentro do construtor
  - `src/AppManager.js:2` — config, cache e crypto importados direto de `./utils`; gateway inline (`:45-46`)
- **Description:** A classe constrói suas dependências.
- **Impact:** Impossível testar com banco ou gateway substitutos.
- **Recommendation:** Composition root em `src/app.js`: cria db, repositórios, gateway e injeta nos
  controllers. (T-05)

### [MEDIUM] N+1 queries no relatório financeiro (AP-15)

- **File:** `src/AppManager.js:83-106`
- **Occurrences:** 3
  - `src/AppManager.js:92` — 1 query de matrículas por curso
  - `src/AppManager.js:104` — 1 query de usuário por matrícula
  - `src/AppManager.js:106` — 1 query de pagamento por matrícula
- **Description:** `GET /api/admin/financial-report = 1 + C + 2E queries` (baseline: 1 + 2 + 6 = 9).
- **Impact:** Cresce linearmente com matrículas; com 10 mil matrículas são 20 mil queries por chamada.
- **Recommendation:** Uma query com `LEFT JOIN` courses → enrollments → users → payments, agregada em
  memória preservando o formato e a ordem da resposta. (T-08)

### [MEDIUM] API deprecated / estilo obsoleto (AP-18)

- **File:** `src/AppManager.js:11-133`
- **Occurrences:** 2
  - `src/AppManager.js:12-21`, `:37`, `:40`, `:50`, `:54`, `:57`, `:69`, `:83`, `:92`, `:104`, `:106`, `:133` — driver em callback (20 chamadas)
  - `src/AppManager.js:29-33`, `:43`, `:46`, `:52`, `:68`, `:81`, `:90`, `:132`, `src/utils.js:9-10` — `let` para valor nunca reatribuído
- **Description:** Ver tabela abaixo. `node --pending-deprecation --throw-deprecation src/app.js` não
  emitiu nenhum `DEP0xxx`.
- **Impact:** Estilo callback é a causa direta de AP-11 e AP-13.
- **Recommendation:** `util.promisify`/wrapper async no driver; `const` onde não há reatribuição. (T-11)

### [LOW] Magic numbers e magic strings (AP-20)

- **File:** `src/AppManager.js:46`
- **Occurrences:** 4
  - `src/AppManager.js:46` — `"4"` como regra de aprovação do gateway
  - `src/AppManager.js:46`, `:48`, `:108`, `:21` — status `'PAID'`/`'DENIED'` literais
  - `src/AppManager.js:37` — `active = 1`
  - `src/AppManager.js:68` — `"123456"` (fecha com AP-16)
- **Description:** Valores de domínio espalhados como literal.
- **Impact:** Mudar o conjunto de status exige caçar strings.
- **Recommendation:** `src/models/constants.js` com `PAYMENT_STATUS`, `COURSE_ACTIVE`. (T-12)

### [LOW] Ruído de legibilidade (AP-21)

- **File:** `src/AppManager.js:29-33`
- **Occurrences:** 5
  - `src/AppManager.js:29-33` — nomes de 1–3 letras (`u`, `e`, `p`, `cid`, `cc`) em código de pagamento
  - `src/AppManager.js:2` — import `totalRevenue` não usado; `src/utils.js:25` exporta `globalCache` sem consumidor
  - `src/utils.js:13`, `src/app.js:13`, `src/AppManager.js:45` — `console.log` como logging
  - `src/app.js:13` — mensagem de boot "Frankenstein LMS"
  - `src/AppManager.js:38`, `:48`, `:60`, `:135` — idioma misturado (path/chaves em inglês, mensagens em português)
- **Description:** Ruído que dificulta leitura.
- **Impact:** Variáveis de 1 letra em código de pagamento escondem bugs como o do AP-11.
- **Recommendation:** Nomes descritivos, logger central em `src/infra/logger.js`, remover imports mortos.
  Mensagens e chaves de resposta mantidas (contrato). (T-11, T-12)

## APIs Deprecated

| Obsoleto | Ocorrências | Equivalente moderno |
|---|---|---|
| driver em callback (`db.run/get/all(sql, params, cb)`) | `src/AppManager.js:12-133` (20x) | wrapper `async` / `util.promisify` + `async/await` |
| `let` para valor nunca reatribuído | `src/AppManager.js:29-132` (12x), `src/utils.js:9-10` (2x) | `const` |

`node --pending-deprecation --throw-deprecation src/app.js`: nenhum warning. `npm outdated`: express
4.22.1 → 4.22.3 (patch), sqlite3 5.1.7 → 6.0.1 (major). `npm audit`: vulnerabilidades transitivas em
`node-gyp`/`tar` (build-time do sqlite3); correção exige sqlite3 6 (major) — fora do escopo.

## Breaking changes propostos

1. **BC-1 [obrigatório — fecha AP-05] — Autenticação por Bearer token.**
   `GET /api/admin/financial-report`: anônimo 200 → **401**; usuário não-admin → **403**; admin → 200.
   `DELETE /api/users/:id`: anônimo 200 → **401**; outro usuário → **403**; dono ou admin → 200.
   Nova rota `POST /api/login` `{email, password}` → `{token}` (aditiva). Usuário seed id 1 passa a ser
   `admin` com senha definida por `ADMIN_SEED_PASSWORD` (a senha literal atual deixa de funcionar).
2. **BC-2 [obrigatório — fecha AP-16] — Validação do checkout.**
   `POST /api/checkout`: `eml` sem formato de email 200 → **400**; conta nova sem `pwd` ou com
   `pwd` < 8 caracteres 200 → **400** (antes recebia a senha `"123456"`); `c_id` não inteiro 404 → **400**;
   `card` fora de 13–19 dígitos 200 → **400** (número em vez de string: crash → 400).
   Efeito no smoke: a linha 3 (`João`, `pwd: "123"`, conta nova) continua 400, mas por validação em vez
   de "Pagamento recusado".
3. **BC-3 [obrigatório — fecha AP-19] — Rate limit.** `POST /api/checkout` e `POST /api/login` passam a
   responder **429** acima do limite por IP (padrão 20 req/min, configurável por env). Uso normal não muda.
4. **BC-4 [opcional — AP-21] — Erros em JSON.** Respostas de erro hoje em `text/plain` (`"Bad Request"`,
   `"Curso não encontrado"`, `"Pagamento recusado"`…) passariam a `{"error": "<mesma mensagem>"}`.
   Status inalterados; cliente que lê o corpo como texto quebra.

## Observações fora do escopo de correção

- `DELETE /api/users/:id` mantém matrículas e pagamentos do usuário apagado (`src/AppManager.js:135`
  admite isso na própria resposta) e o schema não tem FK (`src/AppManager.js:12-16`). Apagar em cascata
  mudaria o faturamento histórico do relatório — é decisão de negócio, não refatoração. Não vira finding.
- Checkout com email de conta existente ignora `pwd` (`src/AppManager.js:73-75`): o comprador paga e a
  matrícula vai para a conta do email. Comportamento de "guest checkout" preservado.

## Baseline de comportamento

7/7 requisições responderam (3/3 endpoints; nenhum 5xx). Nenhuma rota excluída do smoke;
`DELETE /api/users/2` roda por último (apaga o usuário criado no checkout).

```
================================
Total: 17 findings
================================
```

## Resultado da refatoração (Fase 3)

| Severidade | Resolvidos | Não resolvidos |
|---|---|---|
| CRITICAL | 6/6 | — |
| HIGH | 7/7 | — |
| MEDIUM | 2/2 | — |
| LOW | 2/2 | — |

Breaking changes aplicados: BC-1, BC-2, BC-3, BC-4. Recusados: nenhum.
Smoke anônimo: 2/2 rotas sensíveis → 401 (`GET /api/admin/financial-report`, `DELETE /api/users/:id`); as 5
requisições de checkout (pública) = baseline. Smoke autenticado (admin): 7/7 = baseline.

Verificações manuais:

- `card` numérico → 400 com o processo vivo (antes: o processo morria)
- pagamento recusado de conta nova → 400 e a conta **não** fica criada (rollback confirmado: o login dela dá 401)
- aluno → relatório 403; aluno → `DELETE` de outro usuário 403; aluno → `DELETE` de si mesmo 200
- token adulterado → 401
- 18ª tentativa de login no mesmo minuto → 429
- log sem PAN nem chave, só `final 4444`
- `X-Powered-By` ausente
- 12 checkouts concorrentes sem erro de transação

Mudanças de comportamento registradas:

- Linha 3 do smoke (`João`, `pwd: "123"`, conta nova) continua 400, agora por política de senha (BC-2) em
  vez de "Pagamento recusado"
- Erro de banco na busca de curso responde 500 em vez de 404
- Relatório ordenado por `course.id`/`enrollment.id`; antes a ordem era a de chegada dos callbacks (igual no
  baseline)
- Segredo `PAYMENT_GATEWAY_KEY` que estava commitado continua no histórico do git: **rotacione a chave**
