# 03 — Template do Relatório de Auditoria

Formato da saída da Fase 2. Copie a estrutura literalmente e preencha.

Destino: `reports/audit-<slug-do-projeto>.md`.

---

## Regra de renderização — leia antes de escrever

O relatório é um arquivo **`.md`**. Ele será lido renderizado, não como texto puro. Duas construções quebram se você escrever "como sai no terminal":

| Construção | O que o Markdown faz com ela | Consequência |
|---|---|---|
| Linha de `=====` logo abaixo de um texto | Vira heading setext (`<h1>`) | O banner `====` some e o título fica **sem** as duas linhas ao redor |
| Linhas consecutivas sem linha em branco entre elas | Vira um parágrafo só | `Project:`, `Stack:`, `Files:` saem **concatenados numa linha só** |

Portanto, obrigatoriamente:

- **Todo bloco de banner (cabeçalho e rodapé) vai dentro de uma code fence** ` ``` `. É o que preserva o `====` e o alinhamento das colunas.
- **Todo campo de finding é um item de lista com label em negrito**, nunca linha solta.
- **Tabelas ficam em bloco próprio**, fora da lista de bullets — tabela indentada dentro de um `-` não renderiza.

---

## Campos obrigatórios

Finding sem um destes campos está incompleto — não o publique:

| Campo | Regra |
|---|---|
| `### [SEVERIDADE]` | Exatamente `CRITICAL`, `HIGH`, `MEDIUM` ou `LOW`, no título do finding |
| `(AP-xx)` | ID do catálogo, no título |
| `**File:**` | `` `caminho/relativo.ext:linha` `` ou `:linha-linha`. **Linha conferida lendo o arquivo.** |
| `**Description:**` | O que está errado, em uma ou duas frases, citando o identificador real do código |
| `**Impact:**` | A consequência concreta, não a categoria abstrata |
| `**Recommendation:**` | Ação + `T-xx` do playbook |

`**Occurrences:**` é obrigatório quando o mesmo anti-pattern aparece mais de uma vez: número + sub-lista das linhas.

Ordem dos findings: CRITICAL → HIGH → MEDIUM → LOW. Dentro da mesma severidade, mais ocorrências primeiro.

---

## Template

````markdown
```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome-do-diretório>
Stack:   <Linguagem + Framework + versão>
Files:   <N> analyzed | <N> lines of code
Routes:  <N> endpoints
Date:    <YYYY-MM-DD>
================================
```

## Summary

| Severidade | Findings |
|---|---|
| CRITICAL | <n> |
| HIGH | <n> |
| MEDIUM | <n> |
| LOW | <n> |
| **Total** | **<n>** |

## Findings

### [CRITICAL] <Nome do anti-pattern> (AP-xx)

- **File:** `<arquivo:linha>`
- **Description:** <o que está errado>
- **Impact:** <consequência concreta>
- **Recommendation:** <ação> (T-xx)

### [HIGH] <Nome do anti-pattern> (AP-xx)

- **File:** `<arquivo:linha>`
- **Occurrences:** <N>
  - `<arquivo:linha>` — <detalhe>
  - `<arquivo:linha>` — <detalhe>
- **Description:** <...>
- **Impact:** <...>
- **Recommendation:** <...> (T-xx)

<... demais findings ...>

## APIs Deprecated

| Obsoleto | Ocorrências | Equivalente moderno |
|---|---|---|
| `<api>` | `<arquivo:linha>` (<N>x) | `<substituto>` |

## Breaking changes propostos

<Correções que alteram o contrato HTTP, numeradas. "Nenhum." se não houver.
Cada item precisa de aval explícito antes da Fase 3 e leva uma tag:
`[obrigatório — fecha AP-xx]` quando é necessário para fechar finding CRITICAL/HIGH,
`[opcional — AP-xx]` quando o finding é MEDIUM/LOW.>

1. **BC-1 [obrigatório — fecha AP-05] — <título>.** <rotas/chaves afetadas, status antes → depois>
2. **BC-2 [opcional — AP-19] — <título>.** <...>

## Baseline de comportamento

<N>/<N> requisições responderam. Excluídas do smoke: <rotas e por quê>.

```
================================
Total: <N> findings
================================
```
````

---

## Exemplo preenchido

````markdown
### [CRITICAL] SQL Injection por concatenação (AP-02)

- **File:** `models.py:109-111`
- **Occurrences:** 22
  - `models.py:109-111` — `login_usuario`: email e senha concatenados na cláusula WHERE
  - `models.py:28` — `get_produto_por_id`
  - `models.py:291` — busca com `LIKE` montada por concatenação
  - <... 19 demais ...>
- **Description:** Todas as queries de runtime são montadas por concatenação de string com
  valores vindos do corpo da requisição. Nenhuma usa placeholder.
- **Impact:** **Verificado em execução.** `POST /login` com
  `{"email": "admin@loja.com' OR '1'='1", "senha": "qualquer"}` retornou HTTP 200 e
  autenticou como `Admin` sem a senha correta.
- **Recommendation:** Trocar toda montagem por placeholders parametrizados (`?`), como já
  é feito em `database.py:70-73`. (T-02)
````

Repare: a continuação de uma linha longa é **indentada em 2 espaços** para continuar dentro do mesmo bullet. Sem a indentação, ela vira parágrafo separado e perde o alinhamento da lista.

---

## Saída de console

Depois de salvar o arquivo, imprima o sumário **e o índice de findings**, e só então abra o GATE. Aqui o formato de banner é o correto — é terminal, não Markdown:

```
================================
AUDIT COMPLETE
================================
CRITICAL: 4 | HIGH: 5 | MEDIUM: 2 | LOW: 3

[CRITICAL] SQL Injection por concatenação (AP-02)   models.py:109-111  (22x)
[CRITICAL] Credenciais hardcoded (AP-01)            app.py:7           (6x)
[HIGH]     Estado global mutável (AP-09)            database.py:4-11   (3x)
<... um por finding, na ordem do relatório ...>

Total: 14 findings
Report saved: reports/audit-code-smells-project.md
================================
```

O índice é o que permite ao usuário decidir no GATE sem abrir o arquivo.

---

## Resultado da Fase 3 (anexado ao relatório no fim)

````markdown
## Resultado da refatoração (Fase 3)

| Severidade | Resolvidos | Não resolvidos |
|---|---|---|
| CRITICAL | <n>/<n> | <AP-xx — motivo, ou "—"> |
| HIGH | <n>/<n> | <AP-xx — motivo, ou "—"> |
| MEDIUM | <n>/<n> | <AP-xx — residual: o que ficou e qual BC opcional foi recusado> |
| LOW | <n>/<n> | <...> |

Breaking changes aplicados: <BC-n, ...>. Recusados: <BC-n, ... ou "nenhum">.
Smoke anônimo: <n>/<n> rotas sensíveis → 401/403. Smoke autenticado: <n>/<n> = baseline.

Itens mortos (AP-14) — `dead-items.sh`: <n>/<n> OK
| Item | Destino | Consumidor(es) / prova |
|---|---|---|
| `<arquivo>:<símbolo>` | ativado | `<arquivo:linha>`, `<arquivo:linha>` |
| `<arquivo>:<símbolo>` | removido | — |
````

Cada símbolo das Occurrences do AP-14 aparece nessa tabela. "Ativado" sem `arquivo:linha` de quem chama não vale — é o que o `dead-items.sh` imprime como `OK ... N uso(s)`; liste esses usos.

Nas linhas CRITICAL e HIGH, as palavras "parcial" e "residual" não existem: o finding está resolvido (todas as ocorrências) ou não resolvido (falha de validação). Finding não resolvido é reportado com `[!]` no bloco `PHASE 3`.

---

## Erros comuns

| Erro | Correção |
|---|---|
| Banner `====` escrito solto no `.md` | Envolver em code fence — senão vira heading e a linha de cima some |
| `Project:`, `Stack:`, `Files:` em linhas soltas | Mesma coisa: dentro da code fence do cabeçalho |
| `File:`/`Description:`/`Impact:` em linhas soltas | Viram um parágrafo só. Use bullets com label em negrito |
| Tabela indentada dentro de um bullet | Não renderiza. Tabela vai em bloco próprio |
| Linha estimada, não conferida | Abra o arquivo e confirme antes de escrever |
| 20 findings para o mesmo anti-pattern | 1 finding, `**Occurrences:** 20`, linhas na sub-lista |
| `Impact: dificulta a manutenção` | Diga o que quebra: "bypass de login com `' OR '1'='1`" |
| Findings fora de ordem | CRITICAL → LOW, sempre |
| Recommendation do AP-05 protege só parte das rotas listadas ("as demais exigem credencial, trabalho separado") | Recomendação cobre todas as rotas do finding via T-16: o `/login` passa a emitir credencial e cada rota recebe o guard da sua classe |
| Endpoint de SQL/código livre com recomendação "exigir admin" | Recomendação é remover a rota (BC obrigatório) |
| BC necessário para fechar CRITICAL/HIGH marcado como opcional | Tag `[obrigatório — fecha AP-xx]` |
| Matriz do AP-05 com `DELETE /recurso/<id>` em "dono ou admin" e `PUT /recurso/<id>` em "autenticado" | Escritas no mesmo recurso ficam na mesma classe (T-16 → Coerência por recurso) |
| Recommendation do AP-14 "ativar o que é regra do domínio" sem dizer quem chama cada item | Um destino por símbolo: `ativar → <consumidores>` (e quais cópias somem) ou `remover` (catálogo → AP-14) |
| Resultado da Fase 3 declara método de model "ativado" que segue sem chamador, com a regra reescrita em service/middleware | É não resolvido. `dead-items.sh` reprova; ligue o item às cópias ou remova-o |
| Recommendation do AP-04 só troca o código de gravação/login, sem dizer o que acontece com as senhas já gravadas | Inclui "migração no boot que re-hasheia as linhas legadas" (T-10 → Senhas legadas). Toda mudança de formato de dado persistido diz como as linhas existentes migram |
| Resultado da Fase 3 declara CRITICAL n/n com uma ação da Recommendation (ex.: migração no boot) não implementada | É não resolvido. O placar CRITICAL/HIGH vem de `recommendations.sh`, que roda uma prova por ação |
| "AP-16 parcial" / "AP-05 residual" no resultado da Fase 3 | CRITICAL/HIGH é resolvido ou não resolvido. Parcial = não resolvido |
| Só salvar o arquivo, sem dizer nada no terminal | O terminal recebe sumário + índice + caminho do arquivo |
| Seção de deprecated omitida quando nada foi achado | Escreva "Nenhuma API deprecated encontrada" — omitir esconde se a checagem rodou |
