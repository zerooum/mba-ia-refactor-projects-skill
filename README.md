## Análise Manual

### Resumo

| Projeto | Stack | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|:-:|:-:|:-:|:-:|
| `code-smells-project` | Python + Flask 3.1.1 + `sqlite3` puro | 4 | 4 | 5 | 3 | **16** |
| `ecommerce-api-legacy` | Node.js + Express 4.18 + `sqlite3` 5.1 |  4 | 5 | 4 | 3 | **16** |
| `task-manager-api` | Python + Flask 3.0 + Flask-SQLAlchemy 3.1 | 4 | 2 | 6 | 3 | **15** |

---

### 1. code-smells-project

#### P1-01 · [CRITICAL] SQL Injection
- **Local:** `models.py:28, 47-50, 109-111, 289-297` (e demais queries do arquivo)
- **Problema:** as queries são montadas concatenando dados do usuário, sem parâmetros.
- **Por que é relevante:** permite burlar o login e ler ou apagar qualquer dado do banco.

#### P1-02 · [CRITICAL] Endpoints administrativos sem autenticação
- **Local:** `app.py:47-57`, `app.py:59-78`
- **Problema:** `/admin/query` executa qualquer SQL e `/admin/reset-db` apaga o banco, e nenhum dos dois pede autenticação.
- **Por que é relevante:** qualquer pessoa pode vazar ou destruir todos os dados.

#### P1-03 · [CRITICAL] Secret key hardcoded e exposta
- **Local:** `app.py:7`, `controllers.py:289`
- **Problema:** a `SECRET_KEY` está fixa no código e é devolvida pelo `/health`.
- **Por que é relevante:** permite forjar sessões, e o segredo fica no histórico do git.

#### P1-04 · [CRITICAL] Senhas em texto puro
- **Local:** `database.py:31, 76-78`, `models.py:83, 99, 110`
- **Problema:** as senhas são salvas sem hash e retornadas em `GET /usuarios`.
- **Por que é relevante:** vaza a senha de todos os usuários.

#### P1-05 · [HIGH] Debug ligado em produção
- **Local:** `app.py:8, 88`
- **Problema:** `debug=True` com `host="0.0.0.0"`.
- **Por que é relevante:** o debugger do Werkzeug permite executar código remotamente.

#### P1-06 · [HIGH] Sem separação de camadas
- **Local:** `app.py:47-78`, `controllers.py`, `models.py:133-169, 235-273`
- **Problema:** há rotas com SQL, controllers com validação e notificação, e models com regra de negócio.
- **Por que é relevante:** o código fica difícil de testar e de manter, e qualquer mudança afeta tudo.

#### P1-07 · [HIGH] Pedido criado sem transação
- **Local:** `models.py:139-168`
- **Problema:** o estoque é verificado e baixado sem transação, e quantidade negativa não é bloqueada.
- **Por que é relevante:** permite vender além do estoque e aumentar o estoque com quantidade negativa.

#### P1-08 · [MEDIUM] Queries N+1
- **Local:** `models.py:171-201, 203-233`
- **Problema:** é feita uma query por pedido e outra por item.
- **Por que é relevante:** a performance piora conforme o número de pedidos cresce.

#### P1-09 · [MEDIUM] Código duplicado
- **Local:** `controllers.py:28-50` vs `72-90`; `models.py:171-201` vs `203-233`
- **Problema:** a validação de produto e a listagem de pedidos estão copiadas.
- **Por que é relevante:** as cópias já divergiram: a atualização não valida a categoria.

#### P1-10 · [MEDIUM] Validação de entrada ausente
- **Local:** `controllers.py:153-160, 170, 240`
- **Problema:** e-mail, senha e tipos não são validados, e corpo vazio gera erro 500.
- **Por que é relevante:** dados inválidos chegam ao banco e o cliente recebe 500 em vez de 400.

#### P1-11 · [MEDIUM] Tratamento de erro repetido e vazando detalhes
- **Local:** todos os handlers de `controllers.py` (ex.: `10-12`)
- **Problema:** cada função repete `except Exception` e devolve `str(e)` ao cliente.
- **Por que é relevante:** expõe detalhes internos, e não existe tratamento central de erros.

#### P1-12 · [LOW] `print` como log
- **Local:** `controllers.py:8, 57, 161, 179`
- **Problema:** não usa `logging` e imprime e-mails de usuários.
- **Por que é relevante:** o log fica sem nível e expõe dados pessoais.

---

### 2. ecommerce-api-legacy

#### P2-01 · [CRITICAL] God Class
- **Local:** `src/AppManager.js:4-139`
- **Problema:** uma única classe cuida de banco, rotas, validação, pagamento e relatório.
- **Por que é relevante:** é impossível testar ou alterar uma parte isolada.

#### P2-02 · [CRITICAL] Credenciais hardcoded
- **Local:** `src/utils.js:1-7`
- **Problema:** a senha do banco e a chave de pagamento (`pk_live_...`) estão no código.
- **Por que é relevante:** quem acessa o repositório acessa o gateway de pagamento.

#### P2-03 · [CRITICAL] Cartão e chave do gateway em log
- **Local:** `src/AppManager.js:45`
- **Problema:** o número do cartão e a chave do gateway são impressos no console.
- **Por que é relevante:** viola o PCI-DSS e vaza dados sensíveis.

#### P2-04 · [CRITICAL] Hash de senha inseguro
- **Local:** `src/utils.js:17-23`, `src/AppManager.js:68`
- **Problema:** `badCrypto` só usa os primeiros caracteres da senha (`"senhaforte"` e `"senha123"` geram o mesmo hash), e a senha padrão é `"123456"`.
- **Por que é relevante:** na prática, as senhas ficam sem proteção.

#### P2-05 · [HIGH] Rotas administrativas sem autenticação
- **Local:** `src/AppManager.js:80, 131`
- **Problema:** o relatório financeiro e a exclusão de usuário não pedem autenticação.
- **Por que é relevante:** qualquer um vê os dados financeiros ou apaga usuários.

#### P2-06 · [HIGH] Checkout sem transação
- **Local:** `src/AppManager.js:50-72`
- **Problema:** usuário, matrícula e pagamento são gravados em passos separados, sem transação, e o usuário é criado mesmo quando o pagamento é recusado.
- **Por que é relevante:** o fluxo principal do sistema deixa dados inconsistentes.

#### P2-07 · [HIGH] Regra de pagamento dentro da rota
- **Local:** `src/AppManager.js:43-64`
- **Problema:** o pagamento é simulado (`cc.startsWith("4")`) direto no handler, sem service.
- **Por que é relevante:** não dá para testar nem trocar o gateway.

#### P2-08 · [HIGH] Entrada inválida derruba o servidor
- **Local:** `src/AppManager.js:35, 46`
- **Problema:** se `card` vier como número, `cc.startsWith` lança um erro dentro do callback e ninguém trata.
- **Por que é relevante:** um único request malformado derruba a API.

#### P2-09 · [HIGH] Estado global mutável
- **Local:** `src/utils.js:9-15`
- **Problema:** `globalCache` cresce a cada checkout e nunca é limpo.
- **Por que é relevante:** causa vazamento de memória e mantém estado compartilhado entre requisições.

#### P2-10 · [MEDIUM] Queries N+1 no relatório
- **Local:** `src/AppManager.js:83-127`
- **Problema:** faz uma query por curso, por matrícula, por usuário e por pagamento.
- **Por que é relevante:** fica lento conforme a base cresce, quando um único JOIN resolveria.

#### P2-11 · [MEDIUM] Erros ignorados
- **Local:** `src/AppManager.js:57, 92, 104, 133`
- **Problema:** vários callbacks ignoram o `err`, e as respostas misturam texto e JSON.
- **Por que é relevante:** as falhas passam em silêncio.

#### P2-12 · [MEDIUM] Dados órfãos e banco em memória
- **Local:** `src/AppManager.js:7, 131-136`
- **Problema:** apagar um usuário deixa matrículas e pagamentos órfãos, e o banco é `:memory:`.
- **Por que é relevante:** os dados ficam inconsistentes e se perdem a cada restart.

#### P2-13 · [LOW] Strings hardcoded
- **Local:** `src/AppManager.js:46, 108`
- **Problema:** `'PAID'`, `'DENIED'` e `"4"` aparecem soltos no código.
- **Por que é relevante:** um erro de digitação quebra o fluxo sem aviso.

#### P2-14 · [LOW] Código morto
- **Local:** `src/AppManager.js:2`, `src/utils.js:2-5`
- **Problema:** `totalRevenue`, `dbUser`, `dbPass` e `smtpUser` não são usados.
- **Por que é relevante:** confunde quem lê.

---

### 3. task-manager-api

#### P3-01 · [CRITICAL] Senha com MD5
- **Local:** `models/user.py:29, 32`
- **Problema:** usa MD5 sem salt e aceita senha com apenas 4 caracteres.
- **Por que é relevante:** o hash é quebrado facilmente.

#### P3-02 · [CRITICAL] Hash da senha na resposta
- **Local:** `models/user.py:21`
- **Problema:** `to_dict()` inclui o campo `password` e é usado no login e nas rotas de usuário.
- **Por que é relevante:** expõe o hash da senha a qualquer cliente.

#### P3-03 · [CRITICAL] Autenticação falsa
- **Local:** `routes/user_routes.py:71, 210`
- **Problema:** o token é fixo (`fake-jwt-token-<id>`) e nunca validado, e qualquer um pode criar um usuário admin.
- **Por que é relevante:** não existe controle de acesso nenhum.

#### P3-04 · [CRITICAL] Credenciais hardcoded
- **Local:** `app.py:13`, `services/notification_service.py:7-10`
- **Problema:** a `SECRET_KEY` e a senha SMTP estão no código.
- **Por que é relevante:** os segredos ficam versionados no git.

#### P3-05 · [HIGH] Debug ligado
- **Local:** `app.py:34`
- **Problema:** `debug=True` com `host='0.0.0.0'`.
- **Por que é relevante:** permite execução remota de código pelo debugger.

#### P3-06 · [HIGH] Lógica de negócio nas rotas
- **Local:** `routes/task_routes.py:85-223`, `routes/report_routes.py:12-101`
- **Problema:** as rotas fazem validação, regra de negócio e persistência, enquanto `services/` e `utils/helpers.py` existem mas não são usados.
- **Por que é relevante:** as camadas existem só no nome, e a lógica não é reutilizável nem testável.

#### P3-07 · [MEDIUM] Queries N+1 e sem paginação
- **Local:** `routes/task_routes.py:41-57`, `routes/user_routes.py:22`, `routes/report_routes.py:55-57`
- **Problema:** há queries dentro de loops, e `Task.query.all()` não tem paginação.
- **Por que é relevante:** a performance cai com o volume de dados.

#### P3-08 · [MEDIUM] APIs deprecated
- **Local:** `Model.query.get()` em `routes/*.py` (ex.: `task_routes.py:67`); `datetime.utcnow()` em `models/*.py` e `routes/*.py`
- **Problema:** usa APIs obsoletas no lugar de `db.session.get()` e `datetime.now(timezone.utc)`.
- **Por que é relevante:** gera warnings e dificulta upgrades.

#### P3-09 · [MEDIUM] Lógica duplicada
- **Local:** `routes/task_routes.py:30-39, 71-80`, `routes/user_routes.py:171-180`, `routes/report_routes.py:33-43`
- **Problema:** a regra de "tarefa atrasada" se repete em vários lugares, ignorando `Task.is_overdue()`.
- **Por que é relevante:** mudar a regra exige editar todos os pontos.

#### P3-10 · [MEDIUM] `except:` genérico
- **Local:** `routes/task_routes.py:62, 137`, `routes/user_routes.py:130`, `routes/report_routes.py:186`
- **Problema:** captura qualquer exceção sem registrar log, e não há tratamento central de erros.
- **Por que é relevante:** esconde bugs.

#### P3-11 · [MEDIUM] Validação de tipos ausente
- **Local:** `routes/task_routes.py:113, 261`, `routes/report_routes.py:196`
- **Problema:** `priority` enviado como string ou corpo vazio geram erro 500.
- **Por que é relevante:** o cliente recebe 500 em vez de 400.

#### P3-12 · [MEDIUM] CRUD de categorias no arquivo de relatórios
- **Local:** `routes/report_routes.py:157-223`
- **Problema:** as rotas de categoria estão no blueprint de relatórios, e apagar uma categoria deixa tasks órfãs.
- **Por que é relevante:** a responsabilidade fica no lugar errado e os dados ficam inconsistentes.

#### P3-13 · [LOW] Imports não usados
- **Local:** `app.py:7`, `routes/task_routes.py:7`, `utils/helpers.py:3-7`
- **Problema:** `os`, `sys`, `json`, `time` etc. são importados sem uso, e `marshmallow` e `requests` estão no `requirements.txt` sem uso.
- **Por que é relevante:** gera ruído no código.

#### P3-14 · [LOW] Magic numbers
- **Local:** `routes/task_routes.py:110, 113`, `routes/report_routes.py:129`
- **Problema:** status e faixas de prioridade são repetidos no código, mesmo com constantes definidas em `utils/helpers.py:110-116`.
- **Por que é relevante:** gera duplicação e risco de inconsistência.

#### P3-15 · [LOW] Código verboso e `print` como log
- **Local:** `models/task.py:38-60`, `routes/task_routes.py:149`
- **Problema:** usa `if/else` para retornar booleano, ifs aninhados e `print` no lugar de log.
- **Por que é relevante:** dificulta a leitura.

---

## Construção da Skill

### Decisões de design

Estrutura da skill:

```
refactor-arch/
├── SKILL.md                              # orquestra as fases e define as regras
├── references/
│   ├── 01-analise-de-projeto.md          # detectar stack, banco, rotas e nível de organização
│   ├── 02-catalogo-anti-patterns.md      # 21 anti-patterns + APIs deprecated + guardas anti-falso-positivo
│   ├── 03-template-relatorio.md          # formato do relatório da Fase 2
│   ├── 04-guidelines-mvc.md              # regras das camadas e estrutura alvo por stack
│   ├── 05-playbook-refatoracao.md        # 16 transformações com código antes/depois
│   └── 06-validacao.md                   # como subir a app, rodar o smoke e comparar
└── scripts/
    ├── smoke.sh                          # chama todas as rotas e grava o status de cada uma (SMOKE_HEADER opcional para credencial)
    ├── compare.sh                        # compara os .status de duas execuções do smoke, rota a rota
    ├── dead-items.sh                     # prova que cada item morto do AP-14 foi ligado a um consumidor ou removido
    ├── recommendations.sh                # roda uma prova por ação da Recommendation de cada CRITICAL/HIGH e dá o placar
    └── edge-inputs.sh                    # envia NaN, Infinity, inteiro > 2^63 e fração em todo número das rotas
```

**SKILL.md como roteiro, referências como conhecimento.** O `SKILL.md` diz *o que* fazer e em que ordem. O *como* fica nos arquivos de referência. Cada referência é lida só no início da fase que a usa.

**Fluxo em fases com um GATE.** A skill roda `Fase 0 (preflight) → 1 (análise) → 2 (auditoria) → GATE → 3 (refatoração)`. Até o GATE ela só lê o código. No GATE ela usa `AskUserQuestion` com três opções: prosseguir, fazer um commit de checkpoint antes, ou abortar. A pergunta lista os breaking changes `[obrigatório]` (necessários para fechar CRITICAL/HIGH), que fazem parte do "prosseguir"; os `[opcional]` são aprovados um a um.

**Regras invioláveis e racionalizações proibidas.** O `SKILL.md` tem uma tabela de regras que valem em todas as fases: nada é escrito antes do GATE, finding sem `arquivo:linha` conferido não existe, o contrato HTTP não muda (exceto por breaking change obrigatório para fechar CRITICAL/HIGH), CRITICAL/HIGH não vira residual, refatorar é mover e não reescrever, segredo vai para variável de ambiente. Tem também uma tabela com os "atalhos" que o agente costuma tomar e por que eles estão errados, por exemplo: "o projeto já tem `services/`, então tem camada de serviço".

**IDs ligando catálogo, playbook e ondas.** Cada anti-pattern tem um ID (`AP-01`…`AP-21`) e aponta para a transformação que o resolve (`T-01`…`T-16`). Cada transformação pertence a uma onda da Fase 3. Assim, o plano de refatoração sai direto do relatório: `finding → transformação → arquivos → onda`.

**Refatoração em ondas com smoke test.** A Fase 3 roda em ondas de ordem fixa (layout `src/`, config, dados, negócio, rotas, erros/validação, higiene). Depois de cada onda, a app sobe e o `smoke.sh` compara o status de cada rota com o baseline gravado na Fase 1. Se a onda quebrar algo, ela é revertida.

**Saídas com formato fixo.** Os blocos `PHASE 1`, o relatório e o `PHASE 3` têm formato definido e todas as linhas são obrigatórias. Isso deixa os resultados dos 3 projetos comparáveis.

### Anti-patterns do catálogo

O catálogo nasceu da análise manual: cada padrão virou uma entrada. Alguns foram acrescentados para cobrir casos comuns em outras stacks. Cada entrada tem descrição, comandos `rg` de detecção, por que importa, falsos positivos conhecidos e a transformação que resolve.

| Severidade | Anti-patterns | Por que estão no catálogo |
|---|---|---|
| CRITICAL | AP-01 Credenciais hardcoded · AP-02 SQL Injection · AP-03 God Class · AP-04 Senha em texto puro ou hash fraco · AP-05 Endpoint sensível sem autenticação · AP-06 Dado sensível vazado na resposta | Apareceram nos 3 projetos e expõem dados ou impedem qualquer separação de camadas |
| HIGH | AP-07 Regra de negócio na rota · AP-08 Acoplamento sem injeção de dependência · AP-09 Estado global mutável · AP-10 Camada pulada · AP-11 Erro engolido / sem handler central · AP-12 Escrita múltipla sem transação · AP-13 Callback hell · AP-14 Camada fantasma | São as violações de MVC/SOLID que a Fase 3 precisa desfazer. AP-10 e AP-14 existem por causa do `task-manager-api`, que tem pastas de camada sem responsabilidade real |
| MEDIUM | AP-15 N+1 · AP-16 Validação ausente ou divergente · AP-17 Duplicação · AP-18 API deprecated · AP-19 Config ou middleware inseguro | Problemas de performance e padronização encontrados nos 3 projetos |
| LOW | AP-20 Magic numbers/strings · AP-21 Ruído de legibilidade | Imports não usados, `print` como log, nomes ruins e código verboso |

Além da lista, o catálogo traz:

- **Tabelas de APIs deprecated** para Python (`datetime.utcnow()`, `Model.query.get()`…) e Node (`new Buffer`, `url.parse`, driver em callback…), com o equivalente moderno, mais uma forma genérica de detectar: ler os warnings do boot.
- **Regra de agrupamento:** 20 ocorrências do mesmo problema viram 1 finding com 20 linhas, não 20 findings.
- **Regra de promoção:** um MEDIUM sobe para HIGH quando atinge login, pagamento ou dado pessoal.
- **Guardas anti-falso-positivo:** casos que parecem problema mas não são (ver Desafios).

### Como a skill é agnóstica de tecnologia

- **Detecção pelo manifesto, não pela extensão.** `requirements.txt`, `package.json`, `go.mod`, `pom.xml`, `Cargo.toml` etc. dizem a linguagem e as versões. O framework é confirmado pela dependência **e** pela assinatura de rota (`@app.route`, `app.get(`, `@GetMapping`…), com tabela para 10 frameworks.
- **Sinais de detecção cobrem várias sintaxes.** Os comandos `rg` do catálogo pegam concatenação com `+`, f-string do Python e template literal do JS no mesmo padrão.
- **Estrutura alvo por stack, com fallback genérico.** `04-guidelines-mvc.md` define a estrutura para Flask, Express e uma versão genérica (`config · models · controllers · views/routes · middlewares · infra`).
- **Receita por nível de organização, não por linguagem.** A Fase 1 classifica o projeto como monolito flat, camadas nominais ou camadas reais, e a Fase 3 aplica a receita do nível. Um projeto Flask flat e um Express flat recebem o mesmo tratamento.
- **Validação por HTTP.** O `smoke.sh` usa só `curl` e um `rotas.tsv` montado na Fase 1, e o `compare.sh` só `bash`. Não depende de suíte de testes nem da linguagem do projeto.
- **Prova prática:** a pasta da skill foi copiada sem nenhuma alteração para os 3 projetos (`diff -r` entre as cópias é vazio) e rodou em Python/Flask com `sqlite3` puro, em Node/Express com callbacks e em Python/Flask com SQLAlchemy.

### Desafios encontrados

**1. Onde o código deveria terminar.** A primeira versão não dizia onde o código refatorado devia ficar. No `code-smells-project`, o `app.py` da raiz ficou como launcher chamando `src/app.py`. No `task-manager-api`, as camadas já existiam na raiz e a mudança para `src/` só aconteceu na última onda, depois de os arquivos já terem sido editados, então o git perde o histórico de rename.
**Solução:** criei a regra "código da aplicação termina em `src/`", a transformação T-15 e a **onda 0** (`git mv` puro, antes de qualquer edição). Também acrescentei uma tabela com o que quebra ao mover (comando de boot, `instance_path` do Flask, SQLite relativo, `main` do `package.json`) e uma checagem de que a app sobe a partir de outro diretório. A atualização foi aplicada nas 3 cópias da skill.

**2. Corrigir segurança sem quebrar os clientes.** Proteger `/admin/*` ou o `DELETE /api/users/:id` muda o status de 200 para 401, e o smoke test acusa divergência.
**Solução:** a regra "o contrato HTTP não muda" e uma seção **Breaking changes propostos** no relatório. Tudo que altera o contrato é listado ali e só é aplicado se aprovado no GATE. No fim, as divergências do smoke são justificadas uma a uma. A primeira versão dessa regra acabou sendo usada como desculpa para não corrigir — ver Desafio 7.

**3. Falsos positivos na auditoria.** O grep de SQL injection marca `` `Checkout curso ${cid}` `` em `AppManager.js:57`, mas a interpolação está no array de parâmetros, não no SQL. No `task-manager-api`, `Task.title.like(f'%{q}%')` parece injection, mas o ORM parametriza.
**Solução:** a tabela de **guardas anti-falso-positivo** e a regra "o grep localiza, a leitura confirma". O relatório do projeto 2 registra que não há SQL injection, e o do projeto 3 classifica o `like` como LOW (só falta escapar `%`/`_`).

**4. Projeto parcialmente organizado engana.** No `task-manager-api`, a existência de `services/` e `utils/` fazia parecer que as camadas estavam separadas, mas nenhuma rota importava esses módulos.
**Solução:** três testes objetivos para o nível "camadas nominais" (o service é importado? a rota faz query? o método do model é chamado?), os anti-patterns AP-10 (camada pulada) e AP-14 (camada fantasma), e a exigência de registrar no plano, para cada módulo morto, se ele será usado ou removido. No projeto 3, `is_overdue`, `validate_*` e `is_admin` foram reaproveitados, e `NotificationService`, `marshmallow` e `requests` foram removidos. A primeira versão dessa regra não bastou — ver Desafio 8.

**5. Validar sem testes automatizados.** Nenhum dos 3 projetos tem suíte de testes.
**Solução:** capturar um baseline na Fase 1 (app rodando + `smoke.sh` em todas as rotas) e repetir o smoke depois de cada onda, comparando os arquivos `.status`. Uma onda que quebra algo é revertida antes da próxima.

**6. Segredos que continuam no histórico do git.** Mover a `SECRET_KEY` para variável de ambiente não apaga o valor dos commits antigos.
**Solução:** o `.env.example` recebe só placeholder (`CHANGE_ME`), o `.env` vai para o `.gitignore`, e o relatório final de cada projeto termina com a ação obrigatória de rotacionar os segredos expostos.

**7. Preservar o contrato virou desculpa para não corrigir.** Na correção da primeira execução, dois findings graves ficaram abertos. No `code-smells-project`, o AP-05 (CRITICAL) listava 11 rotas sem autenticação, mas a Fase 3 só protegeu as duas `/admin/*`: o `/admin/query` continuou executando SQL livre e rotas como `DELETE /produtos` e `PUT /pedidos/<id>/status` continuaram abertas. No `task-manager-api`, a senha de 4 caracteres que motivou o AP-16 (HIGH) continuou aceita. Em ambos os casos a skill classificou a correção como "muda o contrato" e registrou o resto como residual. A causa estava na própria skill: o playbook não tinha um padrão para emitir credencial no login, o AP-05 apontava para "estrutura de guard + registro de risco", e nada impedia um CRITICAL/HIGH de terminar "parcial".
**Solução:**
- Nova regra inviolável **"CRITICAL/HIGH não vira residual"**: o finding só conta como resolvido quando todas as ocorrências listadas foram corrigidas; parcial = não resolvido, e a validação final reprova.
- A regra do contrato HTTP passou a ter uma exceção explícita: correção de CRITICAL/HIGH que quebra o contrato vira breaking change `[obrigatório]`. Recusar um BC obrigatório no GATE não gera residual, gera falha declarada no `PHASE 3`.
- Nova transformação **T-16 — Emitir e exigir credencial em rotas sensíveis**: o `/login` passa a devolver um token assinado (chave nova é aditiva, não quebra cliente), cada rota do finding é classificada (pública · autenticado · dono-ou-admin · admin · remover) e recebe o guard correspondente. Endpoint que executa SQL vindo da requisição é **removido**, não protegido.
- T-10 passou a aplicar a política de senha mínima quando ela é ocorrência de finding HIGH/CRITICAL.
- O `smoke.sh` ganhou `SMOKE_HEADER`, e a validação depois da T-16 roda duas passadas: anônima (rotas protegidas → 401) e com token de admin (status igual ao baseline).
- Novas racionalizações proibidas cobrem exatamente os atalhos tomados ("protejo só `/admin/*`, o resto é trabalho separado", "a política de senha muda o contrato").

Duas regras complementam essa correção:
- **Coerência por recurso.** Na matriz da T-16, `PUT`, `PATCH` e `DELETE` do mesmo recurso ficam na mesma classe de permissão. Editar o recurso de outro usuário é IDOR tanto quanto apagá-lo, e a checagem de dono fica num helper único chamado por update e delete. No `task-manager-api`, isso deixa editar e apagar task restritos ao responsável ou admin (`TaskService._ensure_owner_or_admin`).
- **Comparação portátil.** O GNU diff não tem `--include`, então `diff -r --include='*.status'` não serve para comparar duas execuções do smoke. A skill traz `scripts/compare.sh`, que lista cada rota divergente e sai com código 1 se houver diferença.

**8. Item morto "ativado" sem ninguém chamar.** Na segunda execução, o relatório do `task-manager-api` tinha um finding HIGH AP-14 que mandava ativar `User.is_admin`. O método continuou sem nenhuma chamada em `models/user.py`, a regra de admin foi reescrita em `middlewares/auth.py` (função homônima `is_admin(actor)`), em `services/user_service.py` (`_is_admin`) e inline em `services/task_service.py`, e mesmo assim o relatório declarou o finding resolvido. Três falhas da skill permitiram isso: o catálogo aceitava "ativar o que é regra do domínio" sem dizer quem passaria a chamar cada item; o playbook só dizia "use o método do model", sem cobrir o caso em que o chamador tem o dict do token e não a entidade (foi aí que nasceu o helper paralelo); e a validação conferia "cada ocorrência tratada" só lendo o código.
**Solução:**
- **Destino por item.** A Recommendation do AP-14 dá a cada símbolo listado `ativar → <quem passa a chamar>` ou `remover`, e as cópias da regra são procuradas pelo corpo, não pelo nome. Virou mínimo de qualidade da Fase 2.
- **Receita no playbook (T-04 → Item morto).** Estado final de `ativar`: definido só no arquivo dono, chamado fora dele, nenhuma cópia sobrevivendo. Chamador sem a entidade não justifica helper: o model expõe a forma pura da regra e o método de instância delega para ela.
- **Prova por script.** Na Fase 3.1 a skill escreve `.refactor-arch/itens-mortos.tsv` (símbolo, destino, arquivo dono, regex do corpo da regra) e o `scripts/dead-items.sh` reprova item `ativar` redefinido em outro arquivo, sem consumidor ou com cópia da regra fora do dono, e item `remover` que ainda aparece. Rodado contra o código daquela execução, ele aponta `auth.py:20` e as três cópias. Virou critério da validação e linha do bloco `PHASE 3`.
- **Dependências à parte.** Na terceira execução, o único FAIL foi `marshmallow`: o pacote tinha saído do `requirements.txt`, mas o grep da palavra casava com o texto de uma task do seed (`'Usar marshmallow ou pydantic'`). A skill não afrouxou o TSV e marcou o AP-14 como não resolvido. A correção foi no script: dependência usa `dep-remover`/`dep-usar`, que olham só o manifesto e as linhas de `import`/`require` (com o nome do módulo quando difere do pacote, `python-dotenv` → `dotenv`), e comentários não contam como uso.

Na terceira execução do `task-manager-api`, `User.is_admin` é a única implementação da regra, chamada pelo guard de rota e pelos services de task e de usuário, e o `dead-items.sh` passa em 24/24 itens.

**9. "Resolvido" com uma parte da Recommendation faltando.** Na quarta execução do `code-smells-project`, o AP-04 (senha em texto puro, CRITICAL) recomendava três ações: hash no cadastro e no seed, `check_password_hash` no login e **migração no boot** que re-hasheia as senhas antigas. As duas primeiras foram feitas, a terceira não, e o relatório declarou 6/6 CRITICAL resolvidos. Num `loja.db` já existente, as senhas continuavam em texto puro e os usuários antigos não conseguiam mais fazer login (`joao@email.com` / `123456` → 401). O smoke não percebeu porque recria o banco a cada passada, e o seed novo já grava com hash. Três falhas da skill permitiram isso: o playbook não tinha padrão de migração (e ainda dizia que texto puro "não é convertível", o que é falso: o valor guardado *é* a senha); a validação nunca rodava sobre dados legados; e nada obrigava conferir cada ação da Recommendation, só as ocorrências.
**Solução:**
- **T-10 → Senhas legadas.** Padrão antes/depois de migração no boot: detector pelo prefixo do formato da biblioteca (`scrypt:`/`pbkdf2:`, `$2b$`), re-hash numa transação, idempotente (hash não vira hash de hash). Para MD5/SHA1, envelopar ou re-hash no próximo login. Virou mínimo de qualidade da Fase 2: Recommendation que muda o formato de um dado persistido diz como as linhas existentes migram.
- **Snapshot do banco legado.** Na Fase 1, antes do smoke, a skill salva o banco como a app original o deixou em `.refactor-arch/db-legado/`. Migração de dado só conta como provada sobre uma cópia desse snapshot: login com a credencial antiga, nenhuma linha fora do formato e segundo boot sem alteração.
- **Recommendation parte a parte.** Na Fase 3.1 a skill escreve `.refactor-arch/recomendacoes.tsv`, uma linha por ação de cada CRITICAL/HIGH com o comando que a prova. O `scripts/recommendations.sh` roda cada linha, marca `FAIL` em ação sem prova ou com comando falhando, e o placar CRITICAL/HIGH do relatório passa a ser o que ele imprime. Rodado contra o código daquela execução, ele reprova o AP-04 com `login legado -> 401`.

**10. Validação que testa só os exemplos escritos à mão.** Na quinta execução do `code-smells-project`, o `recommendations.sh` deu 41/41, mas a revisão achou partes do AP-16 (HIGH, "números com tipo e faixa") ainda abertas. `{"preco": NaN}` respondia 201: o SQLite grava `NULL`, e todo pedido com aquele produto passava a dar 500. Inteiros acima de 2⁶³ (`usuario_id`, `?offset`, `/produtos/99999999999999999999` e mais 6 rotas com `<int:id>`) davam 500 com `OverflowError`. `?preco_min=nan` era aceito, e `estoque` aceitava fração. O check do agente só testava `-5`, string e campo ausente. Encontrei também um segundo problema: o check de contrato comparava um `.refactor-arch/depois` gravado numa onda anterior, ou seja, provava um código que já não era o atual.
**Solução:**
- **T-09 → Valores de borda.** Número só é válido se for finito (`math.isfinite`) e estiver dentro da faixa gravável (`INTEIRO_MAX = 2**63 - 1`). Contagem e id são inteiros. `<int:...>` no path ganha teto (conversor do werkzeug com `max`, fora da faixa → 404). Inclui as equivalentes em Node (`Number.isFinite`, `Number.isSafeInteger`) e o aviso de que, no marshmallow, `Int` não tem teto.
- **`scripts/edge-inputs.sh`.** Lê o `rotas.tsv` e, para cada número do body, da query e do path, envia `NaN`/`±Infinity` (tem que dar 4xx), `99999999999999999999` e `2.5` (não podem dar 5xx). 401/403 contam como falha, porque o guard respondeu antes da validação, e `Traceback` novo no log reprova a rodada. Todo AP-16 tem essa linha no `recomendacoes.tsv`. Contra o código daquela execução: 27 falhas em 109 variantes.
- **A prova é gerada na hora.** Cada check do `recomendacoes.tsv` sobe a app e roda o smoke ou as requisições antes de comparar. Saída gravada em outra onda não conta.

No estado final dos 3 projetos, todos os findings CRITICAL/HIGH estão fechados.

---

## Resultados

### Resumo das auditorias

Relatórios completos em `reports/audit-project-{1,2,3}.md` (cópias de `<projeto>/reports/audit-<projeto>.md`). Projetos 2 e 3: terceira execução, com a skill corrigida pelos Desafios 7 e 8 (projeto 3 em 2026-12-14, projeto 2 em 2026-12-15). Projeto 1: execução de 2026-12-18 com a skill corrigida pelo Desafio 9, mais a correção pós-revisão do Desafio 10 no mesmo dia. A pasta da skill era a mesma nos 3 (`diff -r` vazio).

| Projeto | Stack detectada | Arquivos / LOC | Endpoints | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|:-:|:-:|:-:|:-:|:-:|:-:|
| `code-smells-project` | Python 3 + Flask 3.1.1 + `sqlite3` cru | 4 / 780 | 19 | 6 | 7 | 4 | 2 | **19** |
| `ecommerce-api-legacy` | Node.js 22 + Express 4.22.1 + `sqlite3` 5.1.7 | 3 / 180 | 3 | 5 | 9 | 3 | 2 | **19** |
| `task-manager-api` | Python 3.12 + Flask 3.0.0 + Flask-SQLAlchemy 3.1.1 | 14 / 1158 | 22 | 4 | 5 | 5 | 2 | **16** |

Comparado à análise manual (16 / 16 / 15), a skill encontrou mais findings nos 3 projetos. A contagem não é 1 para 1: a skill agrupa ocorrências do mesmo anti-pattern em um finding (ex.: no projeto 3, camada pulada e fat controller viraram um finding só) e separa anti-patterns que a análise manual juntou, como acoplamento sem injeção de dependência (AP-08), camada pulada (AP-10) e configuração insegura (AP-19). Os promovidos a HIGH (AP-16 nos 3 projetos) atingem login, cadastro de senha ou pagamento.

Situação dos findings após a Fase 3:

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Pendências |
|---|:-:|:-:|:-:|:-:|---|
| `code-smells-project` | 6/6 | 7/7 | 4/4 | 2/2 | nenhuma: CORS restrito (BC-6), rate limit no `/login` (BC-7, `Flask-Limiter`) e paginação (BC-8) aplicados. CRITICAL/HIGH = placar do `recommendations.sh`, 42/42 ações com prova |
| `ecommerce-api-legacy` | 5/5 | 9/9 | 2/3 | 2/2 | AP-19 (MEDIUM): relatório financeiro sem paginação (mudaria o contrato de um relatório agregado); headers, limite de body, porta via env e rate limit (BC-4) aplicados |
| `task-manager-api` | 4/4 | 5/5 | 4/5 | 2/2 | AP-19 (MEDIUM): CORS `*` por padrão (configurável via `CORS_ORIGINS`), sem rate limit no `/login` nem paginação em `GET /tasks` |

Os erros apontados nas correções anteriores estão fechados:
- **AP-05 no projeto 1:** o `/login` emite token assinado; as 11 rotas sensíveis exigem credencial (admin, dono-ou-admin ou autenticado, conforme a matriz da T-16), e `POST /admin/query`, que executava SQL livre, foi **removida** (404).
- **AP-16 no projeto 3:** senha com menos de 8 caracteres responde 400 no cadastro e na troca de senha.
- **AP-04 no projeto 1 (Desafio 9):** `src/infra/schema.py` re-hasheia no boot as senhas legadas. Sobre a cópia do banco original, o boot registra `senhas legadas re-hasheadas: 3`, `joao@email.com` / `123456` responde 200 e o segundo boot não altera nenhuma linha.
- **AP-16 no projeto 1 (Desafio 10):** `NaN`/`Infinity` → 400, inteiro > 2⁶³ no body ou na query → 400, no path → 404, `estoque` fracionário → 400. O `edge-inputs.sh` passa em 109/109 variantes, sem nenhum Traceback.

Breaking changes aplicados: projeto 1 BC-1 a BC-8; projeto 2 BC-1 a BC-4; projeto 3 BC-1 a BC-7. Nenhum recusado.

### Estrutura antes e depois

**1. code-smells-project** — monolito flat → camadas em `src/`

```
ANTES                         DEPOIS
app.py          (88)          src/
controllers.py  (292)         ├── app.py              # create_app (composition root) + entrypoint
database.py     (86)          ├── config/settings.py
models.py       (314)         ├── infra/              # database, schema (DDL + migrações de senha e UNIQUE + seed),
                              │                       # notificador, tokens (itsdangerous)
                              ├── models/             # entidades + *_repository + constantes + errors
                              ├── controllers/        # pedido, produto, usuario, relatorio, sistema
                              ├── views/              # *_routes (15-44 linhas) + serializers + validators
                              │                       # + converters (<int:id> com teto)
                              └── middlewares/        # auth (token assinado + guards), error_handler, rate_limit
```

**2. ecommerce-api-legacy** — God Class → camadas em `src/`

```
ANTES                         DEPOIS
src/app.js         (14)       src/
src/AppManager.js  (141)      ├── app.js              # entrypoint + composition root
src/utils.js       (25)       ├── config/index.js     # tudo via env
                              ├── infra/              # db (promises + transação), schema, seed,
                              │                       # password, paymentGateway, logger,
                              │                       # token (HMAC assinado)
                              ├── models/             # user, course, enrollment, payment, auditLog,
                              │                       # financialReport (1 JOIN), constants, errors
                              ├── controllers/        # auth, checkout, financialReport, user
                              ├── routes/             # auth, checkout, admin, user (14-17 linhas) + validators
                              └── middlewares/        # auth, validate, rateLimit, securityHeaders,
                                                      # asyncHandler, errorHandler
```

`src/utils.js` sumiu inteiro: os 6 itens mortos do AP-14 (`dbUser`, `dbPass`, `smtpUser`, `totalRevenue`, `globalCache`, `logAndCache`) foram removidos, e a receita passou a ser calculada só em `models/financialReportModel.js`. O `dead-items.sh` passa em 6/6.

**3. task-manager-api** — camadas nominais → camadas reais em `src/`

```
ANTES                                   DEPOIS
app.py, database.py, seed.py            src/
models/      (task, user, category)     ├── app.py, seed.py
routes/      (task 299, user 211,       ├── config/settings.py
              report 223 linhas)        ├── infra/database.py
services/    (notification: nunca       ├── models/        # entidades (com as regras e constantes) + *_repository + errors
              importado)                ├── services/      # task, user, category, report, auth
utils/helpers.py (quase nada usado)     ├── routes/        # task, user, category, report, system
                                        │                  # (finas: 19-57 linhas) + serializers
                                        ├── middlewares/   # auth (token assinado + guards), error_handler
                                        └── utils/helpers.py  # format_date, calculate_percentage, validate_email, utcnow
```

As rotas de categoria saíram do blueprint de relatórios. `NotificationService` e os helpers sem uso legítimo (`sanitize_string`, `generate_id`, `log_action`, `parse_date`, `is_valid_color`, `process_task_data`) foram removidos, assim como `marshmallow` e `requests` do `requirements.txt`. `is_overdue`, `validate_*`, `is_admin`, as constantes (agora nos models) e os helpers `format_date`, `calculate_percentage` e `validate_email` passaram a ser a única implementação da regra, cada um com consumidor comprovado pelo `dead-items.sh`.

### Checklist de validação

Legenda: `[x]` verificado · `[!]` verificado com ressalva.

| Item | code-smells-project | ecommerce-api-legacy | task-manager-api |
|---|:-:|:-:|:-:|
| **Fase 1 — Análise** | | | |
| Linguagem detectada corretamente | [x] | [x] | [x] |
| Framework detectado corretamente | [x] | [x] | [x] |
| Domínio da aplicação descrito corretamente | [x] e-commerce | [x] LMS de cursos pagos | [x] gerenciador de tarefas |
| Número de arquivos analisados condiz com a realidade | [x] 4 | [x] 3 | [x] 14 |
| **Fase 2 — Auditoria** | | | |
| Relatório segue o template definido nos arquivos de referência | [x] | [x] | [x] |
| Cada finding tem arquivo e linhas exatos | [x] | [x] | [x] |
| Findings ordenados por severidade (CRITICAL → LOW) | [x] | [x] | [x] |
| Mínimo de 5 findings identificados | [x] 19 | [x] 19 | [x] 16 |
| Detecção de APIs deprecated incluída (se aplicável) | [x] nenhuma API de runtime; concatenação → f-string | [x] | [x] |
| Skill pausa e pede confirmação antes da Fase 3 | [x] | [x] | [x] |
| **Fase 3 — Refatoração** | | | |
| Estrutura de diretórios segue padrão MVC | [x] | [x] | [x] |
| Configuração extraída para módulo de config (sem hardcoded) | [x] | [x] | [x] |
| Models criados para abstrair dados | [x] | [x] | [x] |
| Views/Routes separadas para visualização ou roteamento | [x] `views/` | [x] `routes/` | [x] `routes/` |
| Controllers concentram o fluxo da aplicação | [x] | [x] | [x] papel exercido por `services/` |
| Error handling centralizado | [x] | [x] | [x] |
| Entry point claro | [x] `python src/app.py` | [x] `npm start` → `src/app.js` | [x] `python src/app.py` |
| Aplicação inicia sem erros | [x] | [x] | [x] |
| Endpoints originais respondem corretamente | [x] 30/31 com token de admin + 1 intencional (rota de SQL livre removida) | [x] 8/8 com token de admin | [x] 25/25 com token de admin |
| Rotas sensíveis exigem credencial (sem token) | [x] 19 → 401, 1 → 404 | [x] 3 → 401 | [x] 21 → 401 |
| Itens mortos do AP-14 ligados ou removidos (`dead-items.sh`) | — sem finding AP-14 | [x] 6/6 | [x] 24/24 |
| Cada ação da Recommendation CRITICAL/HIGH com prova (`recommendations.sh`) | [x] 42/42 | — skill anterior ao Desafio 9 | — skill anterior ao Desafio 9 |
| Dado legado migrado sobre cópia do banco original | [x] senhas re-hasheadas, login antigo 200, `UNIQUE` em email | — não verificado (skill anterior ao Desafio 9) | [!] MD5 re-hasheado no login, verificado à mão (skill anterior ao Desafio 9) |
| Entradas de borda rejeitadas (`edge-inputs.sh`) | [x] 109/109 | — skill anterior ao Desafio 10 | — skill anterior ao Desafio 10 |

Checagens finais do `06-validacao.md`, rodadas nos 3 `src/`: nenhum segredo literal, nenhuma query concatenada, nenhum `except:`/`catch {}` vazio, nenhuma rota/controller acessando o banco e nenhum model usando objetos HTTP. O único resultado do grep de API deprecated é uma docstring em `task-manager-api/src/utils/helpers.py:26` que menciona `datetime.utcnow()`. O grep de SQL montado com f-string não acha nada no projeto 1: a busca por lista de ids usa `json_each(?)` com um único parâmetro.

### Logs das aplicações após a refatoração

Projeto 2: validação independente de 2026-12-15, numa cópia do working tree, com banco recriado a cada passada e a app iniciada **fora** da raiz do projeto. O smoke usa o `rotas.tsv` e o baseline gravados pela skill na Fase 1 e roda duas vezes: sem credencial e com o token de admin obtido no login (`SMOKE_HEADER`). A comparação é feita pelo `compare.sh`.

**code-smells-project** — `python src/app.py` (2026-12-18: smoke rodado na hora, depois da correção do Desafio 10; os checks sobem a app em porta e banco temporários, fora da raiz)

```
INFO __main__: Servidor iniciado em http://127.0.0.1:5099
 * Debug mode: off

# com token de admin
DIFF 028-POST-admin-query: 200 -> 404          # BC-2: rota de SQL livre removida
rotas: 31 | iguais: 30 | divergentes: 1

# sem credencial
DIFF 008-POST-produtos: 400 -> 401             # BC-1
DIFF 012-GET-usuarios: 200 -> 401
DIFF 020-POST-pedidos: 201 -> 401
DIFF 025-PUT-pedidos-1-status: 200 -> 401
DIFF 028-POST-admin-query: 200 -> 404          # BC-2
DIFF 031-POST-admin-reset-db: 200 -> 401
...                                            # 20 divergências: 19 → 401 (BC-1) e 1 → 404 (BC-2)
rotas: 31 | iguais: 11 | divergentes: 20       # iguais: as rotas públicas

# boot sobre a cópia do banco legado (.refactor-arch/db-legado/loja.db)
INFO infra.schema: senhas legadas re-hasheadas: 3
POST /login joao@email.com / 123456 -> 200     # antes da correção do Desafio 9: 401

# entradas de borda
bash .claude/skills/refactor-arch/scripts/edge-inputs.sh
variantes: 109 | falhas: 0                     # antes da correção do Desafio 10: 27 falhas

# Recommendation parte a parte
bash .claude/skills/refactor-arch/scripts/recommendations.sh
CRITICAL: 6/6 | HIGH: 7/7                      # 42/42 ações
```

Verificado em execução, com token de cliente: recurso alheio → 403, o próprio → 200; toda rota de admin → 403 (`ap05-auth.sh`). Também: `' OR '1'='1` no login → 401; `quantidade: -5` → 400; `{"preco": NaN}` → 400; `GET /produtos/99999999999999999999` → 404; 13ª tentativa de login no mesmo minuto → 429 (BC-7).

**ecommerce-api-legacy** — `node src/app.js`

```
INFO LMS API rodando na porta 3201
INFO Processando pagamento de 997 no cartão ****4444      # antes: número completo + chave do gateway

# com token de admin
rotas: 8 | iguais: 8 | divergentes: 0

# sem credencial
DIFF 001-GET-api-admin-financial-report: 200 -> 401   # BC-1
DIFF 007-GET-api-admin-financial-report: 200 -> 401
DIFF 008-DELETE-api-users-1: 200 -> 401               # BC-1
rotas: 8 | iguais: 5 | divergentes: 3

# itens mortos do AP-14
itens: 6 | ok: 6 | falhas: 0
```

Verificado em execução, com token de aluno (id 1): relatório financeiro → 403; `DELETE /api/users/1` (próprio) → 200, `DELETE` de outro usuário → 403; token forjado → 401; `card` numérico → 400 com o processo vivo; `pwd` curto → 400; boot com `--throw-deprecation` sem erro.

**task-manager-api** — `python src/seed.py && python src/app.py` (terceira execução, 2026-12-14: saída do `compare.sh` sobre o smoke da última onda gravado pela skill)

```
# com token de admin
rotas: 25 | iguais: 25 | divergentes: 0

# sem credencial
DIFF 003-GET-tasks: 200 -> 401                 # BC-1
DIFF 004-GET-tasks-1: 200 -> 401
DIFF 005-GET-tasks-999: 404 -> 401
...                                            # 21 divergências, todas rotas do BC-1/BC-2
rotas: 25 | iguais: 4 | divergentes: 21        # iguais: /, /health e os dois /login

# itens mortos do AP-14
bash .claude/skills/refactor-arch/scripts/dead-items.sh
itens: 24 | ok: 24 | falhas: 0
```

Verificado em execução (38 casos manuais registrados no relatório): usuário comum em recurso alheio → 403 em PUT e DELETE de `/tasks` e `/users` e em GET de `/users/<id>`, `/users/<id>/tasks` e `/reports/user/<id>`; rotas de admin → 403; autopromoção de `role`/`active` → 403; token adulterado ou `fake-jwt-token-1` → 401; senha curta, `name` vazio e tipo inválido → 400; login com hash MD5 legado → 200, com o hash re-gravado em scrypt.

Os 3 projetos sobem a partir de outro diretório, o que confirma que `.env` e banco são resolvidos a partir da raiz do projeto.

### Comportamento da skill em stacks diferentes

**Detecção.** A stack foi identificada corretamente nos 3 projetos, inclusive versões exatas de dependências. No projeto 2, a skill ignorou o nome do repositório (`ecommerce`) e descreveu o domínio real (LMS de cursos pagos) a partir das tabelas e rotas.

**Mesmo catálogo, achados diferentes.** O catálogo é o mesmo nas 3 cópias, mas o resultado mudou conforme o código:
- **Flask + `sqlite3` cru:** SQL injection (AP-02) foi o finding central, com 22 queries concatenadas. Não houve AP-14: o único código sem uso eram imports, registrados no AP-21.
- **Express + callbacks:** nenhuma SQL injection. Em compensação apareceram callback hell (AP-13), o crash do processo por `card` numérico (ocorrência do AP-16, promovido a HIGH por estar no caminho de pagamento) e um AP-14 em `utils.js`, com 6 itens mortos que receberam destino `remover` um a um.
- **Flask + SQLAlchemy:** o foco passou para camada fantasma (AP-14) e camada pulada (AP-10), com números objetivos (77 chamadas ORM direto nas rotas, `services/` nunca importado). O `like(f'%{q}%')` foi rebaixado a LOW porque o ORM parametriza.

**Receita por nível de organização.** Os projetos 1 e 2 (monolito flat) receberam a mesma sequência de ondas, apesar de serem de linguagens diferentes. O projeto 3 (camadas nominais) teve um plano diferente: decidir, para cada item morto, se seria ativado (e por quem) ou removido, em vez de criar camadas do zero, com a decisão provada pelo `dead-items.sh`.

**Particularidades por stack.**
- No Express, a transação do checkout exigiu converter o driver de callback para promises (`infra/db.js`) antes de mover a regra de negócio. Foi a maior reescrita entre os três projetos.
- No Flask com SQLAlchemy, `onupdate` não dispara quando nenhuma coluna muda, então o `updated_at` explícito em `update_task` foi mantido. O relatório registra essa correção da própria auditoria.
- Na primeira execução, os 3 projetos rodaram antes da regra da onda 0 existir (ver Desafio 1). Na segunda, a onda 0 moveu o código para `src/` com `git mv` antes de qualquer edição: no projeto 3 o git mostra `database.py` e `models/*` como rename, e o projeto 1 não tem mais launcher na raiz.
- A T-16 saiu diferente por stack: `itsdangerous` nos dois projetos Flask (já vem com o Flask) e HMAC com `node:crypto` no Express, sem dependência nova. O projeto 2 não tinha login nenhum: ganhou `POST /api/login` e coluna `role`.

**Limites observados.**
- O smoke compara só status HTTP, então mudanças de corpo (chaves removidas, mensagens unificadas, 404 em JSON) foram verificadas por scripts auxiliares que a skill gerou na Fase 3 (`cmpbody.py`, `cmp-bodies.py`, `run-smoke.sh`). Esses scripts não fazem parte da skill.
- O smoke cobre o que está no `rotas.tsv`, montado na Fase 1. Regras de autorização por dono (usuário comum em recurso alheio) e as BCs de validação que o `rotas.tsv` não exercita foram verificadas em execução com token de usuário comum, como a T-16 pede.
- O smoke roda só como anônimo e como admin, então não prova sozinho a regra de dono. Por isso a validação da T-16 exige testar cada método de escrita (`PUT`/`PATCH`/`DELETE`) com um usuário comum em recurso alheio.
- O smoke recria o banco a cada passada, então não vê dado legado: migração de formato (hash de senha, `UNIQUE`) só é provada sobre a cópia do snapshot da Fase 1 (Desafio 9).
- O `rotas.tsv` tem um exemplo por rota. Entradas de borda ficam a cargo do `edge-inputs.sh`, que deriva as variantes do próprio `rotas.tsv` (Desafio 10). Ele não cobre regras de negócio que só aparecem com valores válidos, como `preco_max=0` ser ignorado na busca, comportamento que já existia no código original.
- O token é stateless: continua valendo até expirar mesmo depois de `reset-db` ou de troca de papel. Fica registrado como decisão de design, não como finding.
- Na primeira execução, itens que mudariam o contrato ficaram como residual — inclusive partes de findings CRITICAL/HIGH (AP-05 no projeto 1, AP-16 no projeto 3). A skill foi corrigida para não permitir isso (Desafio 7); residual agora só existe para MEDIUM/LOW.

---

## Como Executar

### Pré-requisitos

| Ferramenta | Versão usada | Para quê |
|---|---|---|
| [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) | 2.1.x, autenticado (`claude` → `/login`) | Executar a skill |
| Python | 3.12 | Projetos 1 e 3 |
| Node.js | 22 (mínimo 20.12) | Projeto 2 |
| `git`, `curl`, `bash` | — | Checkpoint, smoke test e validação |

A skill fica em `.claude/skills/refactor-arch/` dentro de cada projeto. As três cópias são idênticas (`diff -r` vazio). O Claude Code só carrega skills do projeto se for iniciado **dentro da pasta do projeto**.

A Fase 2 termina com um GATE que usa `AskUserQuestion`, então a skill precisa rodar em **modo interativo**. Não use `claude -p`.

### Executar a skill

Os projetos deste repositório já estão refatorados. Para reproduzir a execução sobre o código original, crie um worktree no commit inicial e copie a skill para cada projeto:

```bash
git worktree add ../refactor-original 6d1ce62
for p in code-smells-project ecommerce-api-legacy task-manager-api; do
  cp -r "$p/.claude" "../refactor-original/$p/"
done
cd ../refactor-original
```

Depois, rode em cada projeto:

```bash
# Projeto 1 — Python/Flask
cd code-smells-project
pip install -r requirements.txt
claude "/refactor-arch"

# Projeto 2 — Node.js/Express
cd ../ecommerce-api-legacy
npm install
claude "/refactor-arch"

# Projeto 3 — Python/Flask + SQLAlchemy
cd ../task-manager-api
pip install -r requirements.txt
python seed.py
claude "/refactor-arch"
```

Com uma sessão já aberta na pasta do projeto, basta digitar `/refactor-arch` ou pedir "faça uma auditoria de arquitetura".

O que acontece em cada execução:

1. **Fases 0 e 1 (somente leitura):** a skill detecta a stack, monta o inventário de rotas em `.refactor-arch/rotas.tsv`, sobe a aplicação e grava o baseline com o `smoke.sh`.
2. **Fase 2:** gera `reports/audit-<projeto>.md`.
3. **GATE:** a skill para e pergunta se deve prosseguir, prosseguir com commit de checkpoint, ou abortar. Os *breaking changes propostos* do relatório também são decididos nesse ponto: os `[obrigatório]` fazem parte do "prosseguir" (recusar um deixa o finding CRITICAL/HIGH aberto e a validação final reprova), os `[opcional]` são aprovados um a um.
4. **Fase 3:** refatora em ondas, rodando o smoke depois de cada uma, e acrescenta o resultado final ao relatório.

`.refactor-arch/` é o diretório de trabalho da skill (baseline, logs de cada onda, plano). Ele entra no `.gitignore` e não faz parte do entregável.

### Rodar os projetos refatorados

Os três projetos leem a configuração do `.env`. O `.env.example` traz placeholders `CHANGE_ME` que **precisam ser trocados** antes do boot.

```bash
# Projeto 1 — http://localhost:5000
cd code-smells-project
pip install -r requirements.txt
cp .env.example .env      # SECRET_KEY, ADMIN_SEED_PASSWORD
python src/app.py

# Projeto 2 — http://localhost:3000
cd ecommerce-api-legacy
npm install
cp .env.example .env      # PAYMENT_GATEWAY_KEY, AUTH_SECRET, ADMIN_EMAIL, ADMIN_SEED_PASSWORD, SEED_STUDENT_PASSWORD
npm start

# Projeto 3 — http://localhost:5000
cd task-manager-api
pip install -r requirements.txt
cp .env.example .env      # SECRET_KEY, SEED_ADMIN/USER/MANAGER_PASSWORD (mín. 8 caracteres)
python src/seed.py
python src/app.py
```

Os projetos 1 e 3 usam a porta 5000; rode um de cada vez ou mude `PORT` no `.env`. Segredos podem ser gerados com `python -c "import secrets; print(secrets.token_hex(32))"`. As senhas `*_SEED_PASSWORD` são as do usuário admin (e demais) criados no primeiro boot/seed: use-as no login para obter o token.

### Validar a refatoração

**1. Smoke test contra o baseline.** Esta é a validação que a skill faz em cada onda. Depende do `.refactor-arch/` criado na Fase 1, ou seja, está disponível no projeto onde a skill rodou. Com a app no ar:

```bash
SK=.claude/skills/refactor-arch/scripts
export BASE_URL=http://localhost:5000

# sem credencial: as rotas protegidas devem divergir (401/403)
bash $SK/smoke.sh .refactor-arch/depois-anon
bash $SK/compare.sh .refactor-arch/baseline .refactor-arch/depois-anon

# com token de admin: igual ao baseline, exceto outros BCs aprovados
TOKEN=$(curl -s -X POST $BASE_URL/login -H "Content-Type: application/json" \
  -d '{"email":"admin@loja.com","senha":"<ADMIN_SEED_PASSWORD>"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")
SMOKE_HEADER="Authorization: Bearer $TOKEN" bash $SK/smoke.sh .refactor-arch/depois
bash $SK/compare.sh .refactor-arch/baseline .refactor-arch/depois && echo "SMOKE OK"
```

O login acima é o do projeto 1. No projeto 2 é `POST /api/login` com `{"eml":"<ADMIN_EMAIL>","pwd":"<ADMIN_SEED_PASSWORD>"}` (`leonan@fullcycle.com.br` é o aluno do seed, não o admin); no projeto 3, `POST /login` com `{"email":"joao@email.com","password":...}`. Restaure o banco antes de cada passada (o smoke tem rotas destrutivas). Toda divergência precisa estar listada no relatório como breaking change aprovado. As divergências esperadas em cada projeto estão em [Resultados → Logs](#logs-das-aplicações-após-a-refatoração). No projeto 2, use `BASE_URL=http://localhost:3000`.

**2. Checagem manual com `curl`.** Não depende do `.refactor-arch/`. Cada bloco confirma que a app responde e que uma correção da auditoria está ativa. As saídas abaixo foram obtidas com os projetos deste repositório.

```bash
# Projeto 1
curl -s localhost:5000/health
# {"ambiente":"producao","counts":{...},"database":"connected","debug":false,"status":"ok","versao":"1.0.0"}   ← sem secret_key/db_path
curl -s -o /dev/null -w "%{http_code}\n" -X POST localhost:5000/admin/query \
  -H "Content-Type: application/json" -d '{"sql":"SELECT 1"}'
# 404   ← rota de SQL livre removida
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE localhost:5000/produtos/1
# 401   ← antes: qualquer um apagava produto
TOKEN=$(curl -s -X POST localhost:5000/login -H "Content-Type: application/json" \
  -d '{"email":"admin@loja.com","senha":"<ADMIN_SEED_PASSWORD>"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")
curl -s -X POST localhost:5000/pedidos -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"usuario_id":1,"itens":[{"produto_id":1,"quantidade":-5}]}'
# {"erro":"Quantidade deve ser um inteiro maior ou igual a 1","sucesso":false}   ← antes: 201 e estoque aumentava
curl -s -X POST localhost:5000/produtos -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"nome":"Teste","preco":NaN,"estoque":1,"categoria":"geral"}'
# {"erro":"Preço deve ser numérico","sucesso":false}   ← antes: 201, e o produto derrubava todo pedido com 500
curl -s -o /dev/null -w "%{http_code}\n" localhost:5000/produtos/99999999999999999999
# 404   ← antes: 500 (OverflowError no SQLite)

# Projeto 2
curl -s -X POST localhost:3000/api/checkout -H "Content-Type: application/json" \
  -d '{"usr":"Ana","eml":"ana@teste.com","pwd":"senhaforte","c_id":1,"card":"4111222233334444"}'
# {"msg":"Sucesso","enrollment_id":2,"token":"..."}
curl -s -w " %{http_code}\n" -X POST localhost:3000/api/checkout -H "Content-Type: application/json" \
  -d '{"usr":"Bia","eml":"bia@teste.com","pwd":"senhaforte","c_id":1,"card":4111}'
# card inválido 400   ← antes: derrubava o processo
TOKEN=$(curl -s -X POST localhost:3000/api/login -H "Content-Type: application/json" \
  -d '{"eml":"<ADMIN_EMAIL>","pwd":"<ADMIN_SEED_PASSWORD>"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")
curl -s -H "Authorization: Bearer $TOKEN" localhost:3000/api/admin/financial-report
# [{"course":"Clean Architecture","revenue":1994,"students":[...]}, ...]   ← sem token: 401

# Projeto 3
curl -s -o /dev/null -w "%{http_code}\n" localhost:5000/tasks
# 401   ← antes: aberto
curl -s -X POST localhost:5000/users -H "Content-Type: application/json" \
  -d '{"name":"Ze Silva","email":"ze@x.com","password":"1234"}'
# {"error":"Senha deve ter no mínimo 8 caracteres"}   ← antes: 201 com senha de 4 caracteres
curl -s -X POST localhost:5000/login -H "Content-Type: application/json" \
  -d '{"email":"joao@email.com","password":"<SEED_ADMIN_PASSWORD>"}'
# {"message":"Login realizado com sucesso","token":"...","user":{...}}   ← token assinado, sem "password" no user
curl -s localhost:5000/tasks -H "Authorization: Bearer <token>"
# [{"category_id":1,"category_name":"Backend",...}, ...]
```

**3. Checagens estáticas.** São as mesmas buscas da seção 5 de `references/06-validacao.md`, rodadas dentro de `src/`. O resultado esperado é vazio em todas:

```bash
grep -rEni "(secret|password|api[_-]?key|token)\s*[:=]\s*['\"][^'\"]{4,}" src   # segredo literal
grep -rEn  "datetime\.utcnow|\.query\.get\(|new Buffer\(|url\.parse\(" src      # API deprecated
grep -rEn  "except\s*:|catch\s*\{\s*\}" src                                     # erro engolido
grep -rEn  "cursor\.execute|\.query\.|db\.session|db\.(run|all|get)\(" src \
     --include='*rout*' --include='*view*' --include='*ontroller*'               # rota acessando banco
```

No projeto 3, o grep de API deprecated encontra uma ocorrência em `src/utils/helpers.py:26`, que é só uma docstring citando `datetime.utcnow()`.

**4. Itens mortos (projetos 2 e 3).** Depende do `.refactor-arch/itens-mortos.tsv` gravado pela skill no plano da Fase 3 (o projeto 1 não tem finding AP-14):

```bash
cd ecommerce-api-legacy && bash .claude/skills/refactor-arch/scripts/dead-items.sh
# itens: 6 | ok: 6 | falhas: 0
cd ../task-manager-api && bash .claude/skills/refactor-arch/scripts/dead-items.sh
# itens: 24 | ok: 24 | falhas: 0
```

**5. Recommendation parte a parte, dado legado e entradas de borda (projeto 1).** Dependem do `.refactor-arch/` gravado pela skill: `recomendacoes.tsv`, os checks em `checks/` e o snapshot `db-legado/loja.db`. Cada check sobe a app numa porta e num banco temporários, então não é preciso deixar a app no ar:

```bash
cd code-smells-project
bash .refactor-arch/checks/ap04-migracao.sh     # banco legado: login antigo 200, tudo em hash, segundo boot idempotente
# OK
bash .refactor-arch/checks/ap16-bordas.sh       # edge-inputs.sh com token de admin sobre o rotas.tsv
# variantes: 109 | falhas: 0
bash .claude/skills/refactor-arch/scripts/recommendations.sh
# CRITICAL: 6/6 | HIGH: 7/7
```
