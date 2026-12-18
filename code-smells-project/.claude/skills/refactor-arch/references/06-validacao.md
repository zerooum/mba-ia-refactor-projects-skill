# 06 — Validação

Como capturar o baseline (Fase 1) e provar que a refatoração não quebrou nada (Fase 3).

Sem suíte de testes, a única prova objetiva é: **a app sobe e todos os endpoints respondem o mesmo status de antes.**

---

## 1. Subir a aplicação

Comando vem do manifesto e do entrypoint detectados na Fase 1. O baseline usa o caminho **original**; da onda 0 (T-15) em diante o entrypoint está em `src/`. O smoke compara HTTP, então o baseline continua válido depois da mudança de caminho.

| Stack | Boot antes da onda 0 | Boot depois da onda 0 | Porta padrão |
|---|---|---|---|
| Flask | `python app.py` | `python src/app.py` | 5000 |
| FastAPI | `uvicorn main:app` | `uvicorn --app-dir src main:app` | 8000 |
| Django | `python manage.py runserver` | `python src/manage.py runserver` | 8000 |
| Express | `npm start` | `npm start` com `scripts.start` → `node src/app.js` | 3000 |
| Go | `go run .` | `go run ./cmd/<app>` | variável |

Rode **em background** e guarde o log:

```bash
cd <projeto>
python src/app.py > .refactor-arch/boot.log 2>&1 &     # antes da onda 0: python app.py
echo $! > .refactor-arch/app.pid
```

Prepare o ambiente antes: `pip install -r requirements.txt` / `npm install`, `.env` presente (a partir do `.env.example`), seed rodado se o README exigir.

### Espere por condição, nunca por `sleep` fixo

```bash
for i in $(seq 1 40); do
  curl -sf -o /dev/null "http://localhost:$PORT/" && break
  sleep 0.25
done
```

Se estourar o timeout, **leia `.refactor-arch/boot.log`**. `Address already in use` significa instância anterior viva — mate pelo pid antes de tentar de novo.

### Snapshot do banco legado (só Fase 1)

Na Fase 1, logo depois que a app original subiu e **antes** do smoke (o smoke pode apagar/resetar dados), guarde o
banco como a app legada o deixou:

```bash
mkdir -p .refactor-arch/db-legado
cp <arquivo do banco> .refactor-arch/db-legado/          # SQLite: loja.db, database.sqlite...
# banco servidor: pg_dump / mysqldump para o mesmo diretório
```

Esse arquivo é o "banco de produção" da validação: é nele que se prova que a Fase 3 não tranca usuários
existentes nem deixa dado legado no formato antigo (§ 5 → Dado legado). O smoke sozinho não prova isso, porque o
banco dele é recriado pelo seed **novo**. Se não der para tirar o snapshot, registre o motivo — todo item de
validação que dependia dele vira `[!]`.

### Derrubar

```bash
kill "$(cat .refactor-arch/app.pid)" 2>/dev/null
```

Sempre derrube antes de editar código. App servindo o módulo antigo produz smoke enganoso.

---

## 2. Smoke test

```bash
# Fase 1 — antes de qualquer mudança
bash .claude/skills/refactor-arch/scripts/smoke.sh .refactor-arch/baseline

# Fase 3 — após cada onda e no fim
bash .claude/skills/refactor-arch/scripts/smoke.sh .refactor-arch/depois
```

O script lê `.refactor-arch/rotas.tsv` e grava, por rota, um `.status` (código HTTP) e um `.body`.

Para comparar duas saídas use `scripts/compare.sh` — **não** `diff -r --include` (o GNU diff não tem `--include` e o comando falha). O script lista cada rota divergente (`DIFF <rota>: <antes> -> <depois>`) e sai com código 1 se houver divergência.

Variáveis: `BASE_URL` (padrão `http://localhost:5000`), `ROTAS` (padrão `.refactor-arch/rotas.tsv`), `SMOKE_HEADER` (opcional: um header enviado em todas as requisições, ex. `Authorization: Bearer <token>`).

### Comparar

```bash
bash .claude/skills/refactor-arch/scripts/compare.sh .refactor-arch/baseline .refactor-arch/depois && echo "SMOKE OK"
```

**Zero divergência de status é obrigatório.** Divergência tem exatamente dois desfechos: é regressão (conserte) ou é melhoria intencional já registrada como breaking change no relatório (documente no resultado final). Não existe terceira opção.

Os `.body` não entram no `diff` automático: id autoincremento, timestamp e ordem mudam legitimamente. Inspecione manualmente as rotas que o relatório indicou como afetadas e confirme que as **chaves** do JSON continuam iguais.

### Smoke autenticado (depois da T-16)

A partir da onda em que a T-16 entra, um smoke só não prova nada: sem credencial as rotas protegidas divergem do baseline (esperado), com credencial ninguém vê se o guard existe. Rode **duas passadas** e compare as duas:

```bash
# 1. anônimo — prova que o guard existe
bash .claude/skills/refactor-arch/scripts/smoke.sh .refactor-arch/depois-anon

# 2. com credencial de admin — prova que nada além do guard mudou
TOKEN_ADMIN=$(curl -s -X POST "$BASE_URL/<rota de login>" -H 'Content-Type: application/json' \
  --data '{"<campo email>":"<admin do seed>","<campo senha>":"'"$ADMIN_SEED_PASSWORD"'"}' | <extrair token>)
SMOKE_HEADER="Authorization: Bearer $TOKEN_ADMIN" \
  bash .claude/skills/refactor-arch/scripts/smoke.sh .refactor-arch/depois

bash .claude/skills/refactor-arch/scripts/compare.sh .refactor-arch/baseline .refactor-arch/depois-anon   # divergências esperadas: só rotas do BC de auth
bash .claude/skills/refactor-arch/scripts/compare.sh .refactor-arch/baseline .refactor-arch/depois        # esperado: zero, exceto outros BCs
```

Critérios:
- **Passada anônima:** toda rota não pública do finding AP-05 responde `401`. Cada divergência tem que ser uma rota listada no BC de autenticação; rota pública divergindo é regressão.
- **Passada com admin:** status idêntico ao baseline, exceto outros BCs aprovados (ex.: rota de SQL livre removida → `404`).
- Para rotas "dono ou admin", teste à mão com um token de usuário comum: recurso próprio → status do baseline; recurso alheio → `403`. Teste **cada método de escrita** do recurso (`PUT`, `PATCH`, `DELETE`): todos têm que dar `403` em recurso alheio.
- Se o login, o cadastro ou um `DELETE` do smoke alteram o usuário admin, ordene `rotas.tsv` para que isso aconteça por último — o mesmo cuidado já usado com rotas destrutivas.

---

## 3. Baseline quebrado

Se a app não sobe **antes** da refatoração:

1. Registre como finding CRITICAL na Fase 2, com o erro do `boot.log`.
2. `rotas.tsv` continua sendo montado (por leitura do código) — ele é o contrato alvo.
3. O baseline vira "app não boota".
4. Fazer a app subir é o primeiro item da Fase 3, e a validação final passa a exigir: boota + todas as rotas respondem status não-5xx.

Se só algumas rotas falham no baseline, registre quais e por quê. Elas **continuam falhando igual** após a refatoração, a menos que a correção estivesse no escopo — nesse caso a melhoria é esperada e documentada.

---

## 4. Validação após cada onda

Sem exceção, ao fim de cada onda da Fase 3:

1. Derrube a app
2. Suba de novo
3. Rode o smoke em diretório próprio (`.refactor-arch/onda-<n>`)
4. `scripts/compare.sh` contra o baseline

Na onda que muda formato de dado persistido (T-10, índice `UNIQUE`, coluna nova), rode também os checks de dado legado de `recomendacoes.tsv` (§ 5 → Dado legado): o smoke dessa onda passa mesmo com a migração faltando.

Da onda que aplica a T-16 em diante, os passos 3–4 viram as duas passadas de "Smoke autenticado" (anônimo + `SMOKE_HEADER` de admin).

Vermelho → **reverta a onda** (`git checkout -- <arquivos>` ou `git stash`), repense, refaça. Não siga para a onda seguinte com o smoke quebrado: a partir daí você não sabe mais qual mudança causou o quê.

---

## 5. Checagem final

Além do smoke:

```bash
# nenhum segredo literal restante
rg -n -i "(secret|password|api[_-]?key|token)\s*[:=]\s*['\"][^'\"]{4,}" --glob '!*.example' --glob '!node_modules'

# nenhuma query montada por concatenação
rg -n "(execute|query|run)\s*\(\s*[\"'].*(SELECT|INSERT|UPDATE|DELETE).*[\"']\s*\+" -i
rg -n "f[\"'].*(SELECT|INSERT|UPDATE|DELETE).*\{" -i

# nenhuma API deprecated catalogada
rg -n "datetime\.utcnow|\.query\.get\(|new Buffer\(|url\.parse\("

# nenhum erro engolido
rg -n "except\s*:|catch\s*\{\s*\}"

# camadas: view não consulta banco, model não conhece HTTP
rg -n "cursor\.execute|\.query\.|db\.session" --glob '*rout*' --glob '*view*'
rg -n "request\.|jsonify|res\.json" --glob '*model*'

# boot sem warning de deprecação
python -W error::DeprecationWarning src/app.py    # ou: node --throw-deprecation src/app.js

# layout: nenhum código da aplicação fora de src/ (exceto layout de toolchain, ver 04-guidelines-mvc.md)
find . -maxdepth 1 -type f \( -name '*.py' -o -name '*.js' -o -name '*.ts' \) ! -name '*.config.*'

# app sobe fora da raiz, com .env e banco resolvidos a partir dela
cd /tmp && python <projeto>/src/app.py

# nenhuma rota executa SQL/código vindo da requisição
rg -n "(execute|exec|run|query|eval)\s*\(\s*(request|req|dados|data|body|payload)" src

# toda rota do finding AP-05 tem guard: liste as rotas registradas com o decorator/middleware
# e cruze com rotas.tsv — cada rota não pública precisa aparecer com require_auth/role/owner
rg -n "require_(auth|role|owner)|requireAuth|requireRole" src
```

Cruze também o relatório com o código: **cada ocorrência** de cada finding CRITICAL/HIGH foi tratada? Finding com parte das ocorrências corrigida é **não resolvido**.

### Recommendation parte a parte (CRITICAL/HIGH)

Corrigir as ocorrências não basta: a Recommendation de um finding costuma ter várias ações, e a que fica de fora é
justamente a que o smoke não exercita. Exemplo real: AP-04 recomendava *hash no cadastro e no seed*, *verificação
no login* e *migração no boot que re-hasheia linhas legadas*. As duas primeiras foram feitas, a terceira não, e o
relatório declarou 6/6 CRITICAL resolvidos — em um banco já existente, as senhas continuaram em texto puro e todo
usuário antigo perdeu o login.

Na Fase 3.1 (plano), escreva `.refactor-arch/recomendacoes.tsv` com **uma linha por ação** da Recommendation de cada
finding CRITICAL/HIGH. Quebre a Recommendation em toda frase que pede algo diferente ("A no cadastro, B no login;
C no boot" = 3 linhas). Cada linha leva o comando que prova a ação:

```
# SEVERIDADE<TAB>FINDING<TAB>PARTE<TAB>VERIFICACAO
CRITICAL	AP-04	hash no cadastro e no seed	grep -qE "hash_senha\(" src/controllers/usuario_controller.py src/infra/schema.py
CRITICAL	AP-04	check_password_hash no login	grep -q "check_password_hash" src/models/usuario.py
CRITICAL	AP-04	migração no boot re-hasheia senhas legadas	bash .refactor-arch/checks/ap04-migracao.sh
CRITICAL	AP-04	contrato HTTP inalterado	bash .refactor-arch/checks/contrato.sh      # sobe a app, roda o smoke agora, compara
HIGH	AP-16	números finitos e na faixa em body/query/path	bash .refactor-arch/checks/ap16-bordas.sh
CRITICAL	AP-05	/admin/query removido	! grep -rq "admin/query" src
```

- `VERIFICACAO` roda a partir da raiz do projeto; exit 0 = ação cumprida. `-` ou vazio = **sem prova = FAIL**.
- **A prova é gerada na hora.** Comando que só lê saída gravada antes (`compare.sh` sobre um `.refactor-arch/depois`
  de outra onda, log antigo) prova o estado de quando aquilo foi gravado, não o código atual. O check sobe a app,
  roda o smoke/requisição e então compara.
- Ação sobre **código** (função usada, rota removida, query parametrizada): `grep`/`rg` basta.
- Ação sobre **comportamento ou dado** (migração, transação, rollback, login, concorrência): o comando **executa** —
  script em `.refactor-arch/checks/`. Grep do nome da função não prova que a migração roda, nem que roda no banco certo.
- Ação sobre **validação de entrada** (AP-16, T-09): além dos exemplos escolhidos à mão (`-5`, string, campo
  ausente), a linha `scripts/edge-inputs.sh` é obrigatória (§ Entradas de borda). Exemplo à mão prova o caso que
  você lembrou; o script prova todo número de todas as rotas.
- O TSV espelha a Recommendation do relatório. Não omita ação, não junte duas numa linha só para uma prova cobrir a
  outra, não afrouxe o comando para passar. Se a ação mudou, a mudança vai para "Decisões" com o motivo.

```bash
bash .claude/skills/refactor-arch/scripts/recommendations.sh   # padrão: .refactor-arch/recomendacoes.tsv
```

O script roda cada linha, imprime `OK`/`FAIL` por ação, `RESOLVIDO`/`NAO RESOLVIDO` por finding e o placar
`CRITICAL: x/y | HIGH: x/y`. **Esse placar é o "Findings Resolved" do relatório final** para CRITICAL e HIGH — não
conte à mão. Um único `FAIL` deixa o finding não resolvido.

### Dado legado

Toda Recommendation que muda o **formato de um dado persistido** — hash de senha (T-10), coluna nova `NOT NULL`,
índice `UNIQUE`, valor normalizado, enum renomeado — tem uma ação "migrar as linhas existentes", explícita ou não.
A prova roda sobre uma **cópia** do snapshot da Fase 1 (§ 1), nunca sobre o original e nunca sobre banco recém-criado:

```bash
#!/usr/bin/env bash
# .refactor-arch/checks/ap04-migracao.sh — AP-04: banco legado continua logando, sem senha fora do formato
# de hash, e o segundo boot não altera nenhuma linha.
set -euo pipefail
PY="${PY:-python}"
LEGADO="${LEGADO:-.refactor-arch/db-legado/loja.db}"
PORT=5099
TMP="$(mktemp -d)"; cp "$LEGADO" "$TMP/loja.db"
export DB_PATH="$TMP/loja.db" PORT
PID=
trap '[ -n "$PID" ] && kill $PID 2>/dev/null; rm -rf "$TMP"' EXIT

subir() {
  "$PY" src/app.py > "$TMP/boot.log" 2>&1 & PID=$!
  for _ in $(seq 1 40); do curl -sf -o /dev/null "http://localhost:$PORT/" && return 0; sleep 0.25; done
  cat "$TMP/boot.log"; return 1
}
senhas() { "$PY" -I -c 'import sqlite3,sys; print(sorted(sqlite3.connect(sys.argv[1]).execute("SELECT id, senha FROM usuarios")))' "$DB_PATH"; }

subir
# 1. credencial que existia antes da refatoração ainda autentica (mesmo status do baseline)
status=$(curl -s -o /dev/null -w '%{http_code}' -H 'Content-Type: application/json' \
  -d '{"email":"joao@email.com","senha":"123456"}' "http://localhost:$PORT/login")
[ "$status" = 200 ] || { echo "login legado -> $status (esperado 200)"; exit 1; }

# 2. nenhuma linha fora do formato de hash da biblioteca
nao_hash=$("$PY" -I -c 'import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute(
  "SELECT COUNT(*) FROM usuarios WHERE senha NOT LIKE ? AND senha NOT LIKE ?", ("scrypt:%", "pbkdf2:%")).fetchone()[0])' "$DB_PATH")
[ "$nao_hash" = 0 ] || { echo "$nao_hash senha(s) fora do formato de hash"; exit 1; }

# 3. idempotente: segundo boot não re-hasheia hash
antes="$(senhas)"; kill $PID; wait $PID 2>/dev/null || true; PID=
subir
[ "$(senhas)" = "$antes" ] || { echo "segundo boot alterou senhas (hash de hash)"; exit 1; }
```

Adapte nomes (variável do caminho do banco, tabela, coluna, credencial do seed legado, prefixos do formato:
`$2b$` para bcrypt, `$argon2` para argon2). A credencial vem do seed **original** — é ela que um usuário real teria.
Sem a migração, o passo 1 responde 401 e o passo 2 conta as linhas em texto puro: o finding fica não resolvido.

### Entradas de borda

Validação que confere só o tipo (`isinstance(v, (int, float))`) passa nos exemplos à mão e quebra nas bordas.
Exemplo real, depois de uma Fase 3 com AP-16 "resolvido": `{"preco": NaN}` → 201 e o produto derruba todo pedido com
500; `/produtos/99999999999999999999` e `{"usuario_id": 99999999999999999999}` → 500 (`OverflowError` no SQLite);
`?preco_min=nan` aceito. Correção: T-09 → Valores de borda.

`scripts/edge-inputs.sh` lê `rotas.tsv` e, para **cada valor numérico** do body JSON, da query string e de cada
segmento numérico do path, envia `NaN`/`Infinity`/`-Infinity` (tem que dar 4xx), `99999999999999999999` e `2.5` no
lugar de inteiro (não podem dar 5xx). 401/403 contam como falha: o guard respondeu antes da validação, então rode com
credencial de admin, contra banco descartável (variante aceita grava dado):

```bash
#!/usr/bin/env bash
# .refactor-arch/checks/ap16-bordas.sh
set -u; source "$(dirname "$0")/lib.sh"; usar_banco novo
# lib.sh é helper seu em .refactor-arch/checks/: subir/token/URL/TMP com porta e banco temporários,
# o mesmo boot do check de dado legado acima
subir || exit 1
T=$(token admin@loja.com "$ADMIN_PW")
BASE_URL="$URL" SMOKE_HEADER="Authorization: Bearer $T" BOOT_LOG="$TMP/boot.log" \
  bash .claude/skills/refactor-arch/scripts/edge-inputs.sh
```

Com `BOOT_LOG`, o script também reprova `Traceback` novo no log durante a rodada. Todo finding AP-16 (ou outro
CRITICAL/HIGH cuja Recommendation fala de validação de entrada) tem essa linha no `recomendacoes.tsv`.

### Itens mortos (AP-14)

Cruzar "no olho" não basta para AP-14: o item morto continua no arquivo, a regra é reescrita em outra camada, e a leitura do relatório conclui que foi "ativado". Prove com o script.

Na Fase 3.1 (plano), escreva `.refactor-arch/itens-mortos.tsv` com **uma linha por símbolo** listado nas Occurrences do AP-14 — o destino vem da Recommendation:

```
# SIMBOLO<TAB>DESTINO<TAB>ARQUIVO_DONO<TAB>PADRAO_DA_REGRA
is_admin	ativar	models/user.py	(==|!=)[[:space:]]*ADMIN_ROLE
is_overdue	ativar	models/task.py	-
NotificationService	remover	-	-
marshmallow	dep-remover	requirements.txt	-
python-dotenv	dep-usar	requirements.txt	dotenv
```

- **Símbolo de código** (`ativar` / `remover`): `ARQUIVO_DONO` é relativo a `src/`; `-` para `remover`. `PADRAO_DA_REGRA` é uma regex ERE do **corpo** da regra, para pegar cópias com outro nome ou inline. Preencha sempre que a regra couber numa expressão (comparação de papel, conjunto de status, cálculo de atraso). `-` só para itens sem corpo reconhecível (classe).
- **Dependência do manifesto** (`dep-remover` / `dep-usar`): `SIMBOLO` é o nome do pacote, `ARQUIVO_DONO` é o manifesto (relativo à raiz do projeto) e a 4ª coluna é o nome do módulo importado quando difere do pacote (`python-dotenv` → `dotenv`). Nunca use `remover`/`ativar` para dependência: o nome do pacote aparece em texto de dado (seed, mensagem) e o grep da palavra dá falso FAIL. `dep-*` olha só o manifesto e as linhas de `import`/`require`.
- Comentários não contam: nem como uso de item `ativar`, nem como resto de item `remover`.

```bash
bash .claude/skills/refactor-arch/scripts/dead-items.sh   # padrão: .refactor-arch/itens-mortos.tsv src
```

Por item, o script reprova (`FAIL`, exit 1) quando:
- `remover` e o símbolo ainda aparece em `src/`;
- `ativar` e o símbolo é **redefinido** em outro arquivo (função homônima = regra reescrita);
- `ativar` e não há **nenhum uso fora do arquivo dono** (ativado sem consumidor);
- `ativar` e `PADRAO_DA_REGRA` casa fora do arquivo dono (cópia inline ou helper paralelo);
- `dep-remover` e o pacote segue no manifesto ou o módulo ainda é importado;
- `dep-usar` e o pacote não está no manifesto ou o módulo não é importado.

Toda linha do finding AP-14 entra no TSV, inclusive dependências: item verificado "à mão" fora do script não conta como verificado.

Qualquer `FAIL` deixa o AP-14 **não resolvido**. Não ajuste o TSV para o script passar (trocar `ativar` por `remover` sem apagar o código, afrouxar o padrão): o TSV espelha a Recommendation do relatório; se o destino mudou, a mudança vai para "Decisões" com o motivo.

Todos vazios + `dead-items.sh` OK + `recommendations.sh` OK (inclui `edge-inputs.sh` quando há AP-16) + smoke verde = Fase 3 aprovada.

---

## 6. Relatar

Marque `[x]` **apenas** o que você verificou rodando o comando. Item não verificado é `[!]` com o motivo ao lado.

O placar de CRITICAL/HIGH em "Findings Resolved" é o que `recommendations.sh` imprimiu, não uma contagem feita à mão.

Finding CRITICAL/HIGH com ocorrência ou ação da Recommendation pendente — inclusive por BC obrigatório recusado no GATE — marca `Zero CRITICAL/HIGH findings remaining` como `[!]`. Ele não aparece como "residual" nem como "parcial": aparece como falha, com o AP-xx e o que ficou aberto.

Quando algo falhar, diga o que falhou, o comando que provou a falha e a saída dele. Sucesso parcial relatado como sucesso é pior que falha relatada.
