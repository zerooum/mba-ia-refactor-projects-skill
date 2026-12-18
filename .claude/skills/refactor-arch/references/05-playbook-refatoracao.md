# 05 — Playbook de Refatoração

16 transformações. Cada uma resolve anti-patterns específicos do catálogo (T-15 resolve o layout exigido em `04-guidelines-mvc.md`).

| ID | Transformação | Resolve | Onda |
|---|---|---|---|
| [T-01](#t-01--extrair-configuração-para-env-vars) | Extrair configuração para env vars | AP-01, AP-19 | 1 |
| [T-02](#t-02--parametrizar-queries) | Parametrizar queries | AP-02 | 2 |
| [T-03](#t-03--quebrar-god-file-em-camadas) | Quebrar God File em camadas | AP-03 | 3-4 |
| [T-04](#t-04--extrair-regra-de-negócio-da-rota) | Extrair regra de negócio da rota | AP-07, AP-10, AP-14, AP-17 | 3 |
| [T-05](#t-05--repository-com-injeção-de-dependência) | Repository com injeção de dependência | AP-08, AP-10 | 2 |
| [T-06](#t-06--eliminar-estado-global) | Eliminar estado global | AP-09 | 4 |
| [T-07](#t-07--centralizar-error-handling) | Centralizar error handling | AP-06, AP-11, AP-17 | 5 |
| [T-08](#t-08--resolver-n1) | Resolver N+1 | AP-15 | 3 |
| [T-09](#t-09--camada-de-validação-de-entrada) | Camada de validação de entrada | AP-16, AP-19 | 5 |
| [T-10](#t-10--hash-de-senha-e-serialização-segura) | Hash de senha e serialização segura | AP-04, AP-06 | 5 |
| [T-11](#t-11--substituir-api-deprecated) | Substituir API deprecated | AP-18, AP-21 | 6 |
| [T-12](#t-12--extrair-constantes-nomeadas) | Extrair constantes nomeadas | AP-20, AP-21 | 6 |
| [T-13](#t-13--conexão-e-transação) | Conexão e transação | AP-09, AP-12 | 2 |
| [T-14](#t-14--callback-hell--asyncawait) | Callback hell → async/await | AP-13 | 3 |
| [T-15](#t-15--mover-o-código-para-src) | Mover o código para `src/` | layout | 0 |
| [T-16](#t-16--emitir-e-exigir-credencial-em-rotas-sensíveis) | Emitir e exigir credencial em rotas sensíveis | AP-05, AP-04 (token falso) | 5 |

---

## T-01 — Extrair configuração para env vars

**Antes**
```python
# app.py
SECRET_KEY = "minha-chave-super-secreta-123"
DEBUG = True
app.run(host="0.0.0.0", port=5000, debug=True)
```

**Depois**
```python
# config/settings.py
import os

class Settings:
    SECRET_KEY = os.environ["SECRET_KEY"]          # obrigatório: falha no boot se faltar
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    PORT = int(os.getenv("PORT", "5000"))
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///loja.db")
```
```bash
# .env.example  (commitado)
SECRET_KEY=CHANGE_ME
DEBUG=false
PORT=5000
```

**Cuidados**
- Segredo obrigatório usa `os.environ[...]` e derruba o boot se faltar. Default silencioso reintroduz o problema.
- `.env.example` recebe `CHANGE_ME`, **nunca** o valor que estava no código.
- `.env` vai para o `.gitignore`.
- O segredo que estava commitado está comprometido: avise que precisa ser rotacionado. Removê-lo do código não o desvaza do histórico do git.

**Validar:** `rg -n -i "secret|password|api_key" --glob '!*.example'` não retorna valor literal; a app boota com `.env` presente e falha com mensagem clara sem ele.

---

## T-02 — Parametrizar queries

**Antes**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
cursor.execute("SELECT * FROM produtos WHERE nome LIKE '%" + termo + "%'")
```

**Depois**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
cursor.execute("SELECT * FROM produtos WHERE nome LIKE ?", (f"%{termo}%",))
```

**Cuidados**
- O placeholder substitui **valor**, nunca identificador. Nome de tabela/coluna dinâmico exige allowlist:
  ```python
  ORDENACOES = {"preco": "preco", "nome": "nome"}
  coluna = ORDENACOES.get(param, "id")          # nunca interpole o param direto
  ```
- Placeholder varia: `?` (sqlite, mysql), `%s` (psycopg), `$1` (node-postgres), `:nome` (SQLAlchemy text).
- Filtro opcional monta a query por partes, mas só de trechos **fixos**:
  ```python
  sql, params = "SELECT * FROM produtos WHERE 1=1", []
  if categoria:
      sql += " AND categoria = ?"; params.append(categoria)
  ```
- `LIKE`: o `%` vai no parâmetro, não na string SQL.

**Validar:** nenhuma chamada de query com `+`, f-string ou template literal no primeiro argumento. Teste de fumaça: enviar `' OR '1'='1` no login deve retornar 401, não 200.

---

## T-03 — Quebrar God File em camadas

**Antes** — `AppManager.js` (141 linhas) cria conexão, roda DDL, semeia, registra rotas e implementa checkout.

**Depois**
```js
// infra/db.js — só conexão
const sqlite3 = require('sqlite3');
const { promisify } = require('util');

function createDb(url) {
  const db = new sqlite3.Database(url);
  return { all: promisify(db.all.bind(db)), get: promisify(db.get.bind(db)), run: promisify(db.run.bind(db)) };
}
module.exports = { createDb };
```
```js
// models/enrollmentModel.js — só persistência
class EnrollmentModel {
  constructor(db) { this.db = db; }
  create(userId, courseId) {
    return this.db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
  }
}
module.exports = { EnrollmentModel };
```
```js
// controllers/checkoutController.js — só caso de uso
class CheckoutController {
  constructor(users, enrollments, payments, gateway) { /* ... */ }
  async execute({ name, email, password, courseId, card }) { /* orquestra */ }
}
```
```js
// routes/checkoutRoutes.js — só HTTP
router.post('/api/checkout', async (req, res, next) => {
  try { res.status(201).json(await controller.execute(req.body)); }
  catch (err) { next(err); }
});
```

**Cuidados**
- Mova **um domínio por vez**, rodando o smoke entre cada um. Quebrar os 4 domínios de uma vez torna impossível saber qual movimentação quebrou.
- Use `git mv` quando for movimentação pura de arquivo.
- Copie o corpo da função sem reescrever a lógica. Otimização entra depois, em transformação própria.
- Migre o DDL e o seed para um comando explícito (`init_db`, `seed.js`), fora do import do módulo.

**Validar:** nenhum arquivo importa de uma camada acima da sua; smoke idêntico ao baseline após cada domínio movido.

---

## T-04 — Extrair regra de negócio da rota

**Antes**
```python
@app.route("/produtos", methods=["POST"])
def criar_produto():
    data = request.get_json()
    if data["preco"] < 0:
        return jsonify({"erro": "preço inválido"}), 400
    if len(data["nome"]) < 2 or len(data["nome"]) > 200:
        return jsonify({"erro": "nome inválido"}), 400
    if data["categoria"] not in ["eletronicos", "roupas", "alimentos"]:
        return jsonify({"erro": "categoria inválida"}), 400
    return jsonify(models.criar_produto(data))
```

**Depois**
```python
# controllers/produto_controller.py
class ProdutoController:
    def __init__(self, repo): self.repo = repo

    def criar(self, dados: dict) -> dict:
        produto = Produto.from_dict(dados)     # invariantes no model
        return self.repo.inserir(produto)
```
```python
# models/produto.py
CATEGORIAS_VALIDAS = frozenset({"eletronicos", "roupas", "alimentos"})
NOME_MIN, NOME_MAX = 2, 200

@dataclass
class Produto:
    nome: str; preco: float; categoria: str; estoque: int

    def __post_init__(self):
        if not NOME_MIN <= len(self.nome) <= NOME_MAX:
            raise ValidationError("nome deve ter entre 2 e 200 caracteres")
        if self.preco < 0:
            raise ValidationError("preco não pode ser negativo")
        if self.categoria not in CATEGORIAS_VALIDAS:
            raise ValidationError(f"categoria deve ser uma de {sorted(CATEGORIAS_VALIDAS)}")
```
```python
# views/produto_routes.py
@bp.post("/produtos")
def criar_produto():
    return jsonify(controller.criar(request.get_json())), 201
```

**Cuidados**
- Regra que valida **o dado em si** (faixa, formato, invariante) vai para o Model. Regra que coordena **o caso de uso** (verificar estoque, aplicar desconto, notificar) vai para o Controller.
- Se a mesma regra existia duplicada entre create e update, ela passa a existir uma vez só — e as duas rotas passam a se comportar igual. **Isso muda o comportamento do update**: registre como mudança intencional no relatório final.
- Quando existir método de model já implementado e nunca chamado (AP-14), use-o em vez de escrever lógica nova — ver "Item morto" abaixo.
- `ValidationError` é exceção de domínio, mapeada para 400 pelo error handler (T-07). O Model continua sem conhecer HTTP.

**Validar:** o handler tem ≤ 8 linhas; o controller é chamável de um script sem Flask; smoke preserva os status codes.

### Item morto (AP-14): ligar ou remover

Todo símbolo listado no finding AP-14 termina em um de dois estados. Não existe terceiro ("continua lá, a regra foi feita em outro lugar").

| Destino | Estado final exigido |
|---|---|
| `ativar` | Definido **só** no arquivo dono; chamado por pelo menos um consumidor fora dele; **nenhuma** cópia da regra (inline, helper com outro nome, função homônima em outra camada) sobrevive |
| `remover` | O símbolo não aparece em lugar nenhum de `src/` |

**Antes** — método de model morto, regra reescrita em duas camadas
```python
# models/user.py
def is_admin(self):                     # nunca chamado
    return self.role == ADMIN_ROLE

# middlewares/auth.py
def is_admin(actor):                    # cópia homônima
    return bool(actor) and actor.get('role') == ADMIN_ROLE

# services/user_service.py
def _is_admin(actor):                   # cópia com outro nome
    return bool(actor) and actor.get('role') == ADMIN_ROLE
```

**Depois** — o model é a única implementação; quem tem só o papel (token, dict) chama a forma pura dele
```python
# models/user.py
class User(db.Model):
    @staticmethod
    def role_is_admin(role) -> bool:    # regra única, sem depender da entidade
        return role == ADMIN_ROLE

    def is_admin(self) -> bool:         # entidade delega para a mesma regra
        return User.role_is_admin(self.role)

# middlewares/auth.py e services/user_service.py
from models.user import User
if not User.role_is_admin(actor.get('role')): ...
```

**Passos**
1. Para cada item `ativar`, levante as cópias pelo **corpo** da regra (`rg -n "== *ADMIN_ROLE"`), não só pelo nome. Função homônima em outra camada, `_helper` privado e condição inline são todas cópias.
2. Troque **cada** cópia por chamada ao item e apague a cópia.
3. Chamador sem a entidade (tem dict do token, id, payload) **não** justifica helper paralelo: exponha no model a forma pura da regra (`staticmethod`/função do módulo) e faça o método de instância delegar para ela. Só carregue a entidade do banco se o chamador já precisar dela por outro motivo.
4. Item sem consumidor legítimo (ativá-lo inventaria comportamento, ex.: envio de e-mail) → `remover`.
5. Registre a linha em `.refactor-arch/itens-mortos.tsv` (formato em `06-validacao.md` → Itens mortos).

**Validar:** `bash .claude/skills/refactor-arch/scripts/dead-items.sh` sai com 0.

---

## T-05 — Repository com injeção de dependência

**Antes**
```python
# models.py
from database import get_db                 # conexão global importada

def get_produto(id):
    cursor = get_db().cursor()
    cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))
    ...
```

**Depois**
```python
# models/produto_repository.py
class ProdutoRepository:
    def __init__(self, db):                  # dependência injetada
        self.db = db

    def buscar_por_id(self, produto_id: int) -> Produto | None:
        row = self.db.query_one("SELECT * FROM produtos WHERE id = ?", (produto_id,))
        return Produto.from_row(row) if row else None
```
```python
# src/app.py — composition root
repo = ProdutoRepository(db)
controller = ProdutoController(repo)
```

**Cuidados**
- Repository devolve objeto de domínio, não `sqlite3.Row` nem dict cru — senão o acoplamento ao driver vaza para cima.
- Um repository por agregado, não por tabela.
- A conversão linha→objeto (`from_row`) mora em um lugar só. Ela costuma estar duplicada 3-4 vezes no código de origem.
- Sem herança de "BaseRepository" no primeiro passo. Abstraia só quando houver repetição real.

**Validar:** `rg "^from database import|cursor\.execute" controllers/ views/` não retorna nada.

---

## T-06 — Eliminar estado global

**Antes**
```js
// utils.js
let globalCache = {};        // cresce sem limite
let totalRevenue = 0;        // exportado por valor: mutação nunca se propaga
module.exports = { globalCache, totalRevenue };
```
```python
# database.py
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect(DB, check_same_thread=False)   # 1 conexão p/ todas as threads
    return db_connection
```

**Depois**
```js
// infra/cache.js — instância com limite, criada na composition root
class Cache {
  constructor({ maxSize = 500, ttlMs = 60000 } = {}) { this.store = new Map(); /* ... */ }
  get(k) { /* ... */ }
  set(k, v) { if (this.store.size >= this.maxSize) this.store.delete(this.store.keys().next().value); /* ... */ }
}
module.exports = { Cache };
```
```python
# infra/database.py — conexão por request, sem global
class Database:
    def __init__(self, path): self.path = path

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
```

**Cuidados**
- `check_same_thread=False` não torna a conexão thread-safe: só desliga o aviso. Conexão por request (ou pool) é a correção.
- Valor agregado que era global (`totalRevenue`) passa a ser calculado por query ou guardado no banco. Contador em memória é perdido no restart e não existe entre workers.
- Flask: `g` + `teardown_appcontext` resolve o ciclo por request.
- Toda instância passa a ser criada na composition root e injetada.

**Validar:** `rg "^(let|var) \w+ = (\{\}|\[\]|0)|global \w+"` só retorna constantes; duas requisições concorrentes não corrompem estado.

---

## T-07 — Centralizar error handling

**Antes** — o mesmo bloco em 14 handlers:
```python
try:
    ...
except Exception as e:
    return jsonify({"erro": str(e)}), 500     # vaza schema e caminho
```

**Depois**
```python
# models/errors.py
class DomainError(Exception): status = 400
class ValidationError(DomainError): status = 400
class NotFoundError(DomainError): status = 404
class UnauthorizedError(DomainError): status = 401
class ForbiddenError(DomainError): status = 403
```
```python
# middlewares/error_handler.py
import logging
log = logging.getLogger(__name__)

def register_error_handlers(app):
    @app.errorhandler(DomainError)
    def handle_domain(e):
        return jsonify({"erro": str(e)}), e.status

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        log.exception("erro não tratado")             # detalhe vai para o log
        return jsonify({"erro": "erro interno"}), 500  # cliente recebe mensagem genérica
```
```js
// middlewares/errorHandler.js — Express: 4 argumentos, registrado por último
function errorHandler(err, req, res, next) {
  if (err instanceof DomainError) return res.status(err.status).json({ erro: err.message });
  logger.error({ err }, 'erro não tratado');
  res.status(500).json({ erro: 'erro interno' });
}
```

**Cuidados**
- **`str(e)` nunca vai para o cliente.** Detalhe no log, mensagem genérica na resposta.
- Express: o middleware de erro tem **4 parâmetros** e é registrado **depois** de todas as rotas. Handler async precisa de `next(err)` — erro em promise não chega ao middleware sozinho.
- Não altere os status codes que o baseline registrou. Se um caminho hoje devolve 500 onde deveria ser 404, corrija **e registre como breaking change** — o smoke vai acusar.
- Troque `except:` pelado por exceção específica. `except:` captura até `KeyboardInterrupt`.
- Nenhum callback pode ignorar `err`.

**Validar:** `rg "except\s*:|catch\s*\{\s*\}|str\(e\)"` vazio; os handlers não têm mais `try/except`; rota inexistente devolve JSON, não HTML.

---

## T-08 — Resolver N+1

**Antes**
```python
pedidos = db.query("SELECT * FROM pedidos WHERE usuario_id = ?", (uid,))
for pedido in pedidos:
    itens = db.query("SELECT * FROM itens_pedido WHERE pedido_id = ?", (pedido["id"],))
    for item in itens:
        nome = db.query_one("SELECT nome FROM produtos WHERE id = ?", (item["produto_id"],))
```

**Depois**
```python
rows = db.query("""
    SELECT p.id AS pedido_id, p.total, p.status,
           i.quantidade, i.preco_unitario,
           pr.id AS produto_id, pr.nome AS produto_nome
      FROM pedidos p
      LEFT JOIN itens_pedido i ON i.pedido_id = p.id
      LEFT JOIN produtos pr    ON pr.id = i.produto_id
     WHERE p.usuario_id = ?
     ORDER BY p.id
""", (uid,))
pedidos = agrupar_por_pedido(rows)      # 1 query no lugar de 1 + N + N*M
```

Com ORM:
```python
# antes: 1 + 2N queries
tasks = Task.query.all()
for t in tasks:
    user = User.query.get(t.user_id)

# depois: 1 query
tasks = db.session.execute(
    select(Task).options(joinedload(Task.user), joinedload(Task.category))
).unique().scalars().all()
```

Agregação:
```python
# antes: 4 queries de count
# depois: 1
select(Task.status, func.count()).group_by(Task.status)
```

**Cuidados**
- `LEFT JOIN` preserva o pai sem filhos; `INNER JOIN` o descarta — a escolha errada muda o resultado da API.
- JOIN duplica as colunas do pai: agrupe ao montar o objeto.
- SQLAlchemy: `joinedload` para 1:1/N:1, `selectinload` para coleções grandes; `.unique()` é obrigatório com `joinedload` em coleção.
- Delete em laço vira `ON DELETE CASCADE` ou `delete()` em massa.
- Mantenha o **formato de saída idêntico**. O smoke compara status, mas mudança de shape quebra o cliente.

**Validar:** conte as queries antes e depois (log do driver, `echo=True` no SQLAlchemy); o body da resposta permanece equivalente.

---

## T-09 — Camada de validação de entrada

**Antes**
```python
data = request.get_json()
if data["preco"] < 0:                      # TypeError se vier "10" (string) → 500
    return jsonify({"erro": "inválido"}), 400
priority = int(request.args.get("priority"))   # 500 em ?priority=abc
```

**Depois**
```python
# views/schemas.py
class ProdutoInput(Schema):
    nome = fields.Str(required=True, validate=validate.Length(min=2, max=200))
    preco = fields.Float(required=True, validate=validate.Range(min=0))
    categoria = fields.Str(required=True, validate=validate.OneOf(sorted(CATEGORIAS_VALIDAS)))
    estoque = fields.Int(required=True, validate=validate.Range(min=0))
```
```python
# middlewares/validate.py
def validar(schema):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            try:
                kw["dados"] = schema().load(request.get_json() or {})
            except MarshmallowValidationError as e:
                raise ValidationError(e.messages)     # vira 400 no handler central
            return fn(*a, **kw)
        return wrapper
    return decorator

@bp.post("/produtos")
@validar(ProdutoInput)
def criar_produto(dados):
    return jsonify(controller.criar(dados)), 201
```
```js
// Express
const schema = z.object({ eml: z.string().email(), c_id: z.number().int().positive() });
router.post('/api/checkout', validate(schema), handler);
```

### Valores de borda: tipo certo não basta

`isinstance(v, (int, float))` aceita valores que passam no tipo e quebram depois. O `json.loads` do Python (e o
`request.get_json()` do Flask) aceita `NaN`, `Infinity` e `-Infinity` fora do padrão JSON, e inteiro de qualquer
tamanho. Exemplo real (code-smells-project, depois da refatoração):

- `{"preco": NaN}` → `NaN < 0` é `False`, passa → SQLite grava `NULL` → todo pedido com o produto dá **500**
  (`TypeError: NoneType * int`).
- `{"usuario_id": 99999999999999999999}` ou `?offset=99999999999999999999` → **500**
  (`OverflowError: Python int too large to convert to SQLite INTEGER`).
- `{"estoque": 2.5}` → aceito num campo que é contagem.

**Antes**
```python
def _eh_numero(v):  return isinstance(v, (int, float)) and not isinstance(v, bool)
def _eh_inteiro(v): return isinstance(v, int) and not isinstance(v, bool)
if not _eh_numero(dados["estoque"]): ...          # aceita 2.5, NaN, Infinity
numero = int(request.args["offset"])              # aceita 10**20
```

**Depois**
```python
# views/validators.py
import math

INTEIRO_MAX = 2**63 - 1          # maior INTEGER do SQLite / BIGINT; Node: Number.MAX_SAFE_INTEGER

def _eh_numero(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and abs(v) <= INTEIRO_MAX

def _eh_inteiro(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and -INTEIRO_MAX <= v <= INTEIRO_MAX
```
```python
# query param: mesma faixa; float("nan") e float("inf") também são aceitos por float()
def _float_arg(nome):
    valor = float(request.args[nome])                 # ValueError → 400
    if not math.isfinite(valor): raise ValidationError(f"{nome} deve ser numérico")
```
```js
// Node: Number.isFinite e Number.isSafeInteger (JSON.parse não aceita NaN, mas aceita 1e400 → Infinity)
const ehNumero = (v) => typeof v === 'number' && Number.isFinite(v);
const ehInteiro = (v) => Number.isSafeInteger(v);
```

- Campo que é contagem ou identificador (`estoque`, `quantidade`, `*_id`, `limit`, `offset`) é **inteiro**, não número.
- Lib de schema: confira o comportamento em vez de presumir. No marshmallow 3, `fields.Float` rejeita NaN/infinito
  por padrão (`allow_nan=False`), mas `fields.Int` não tem teto: dê `validate.Range(max=INTEIRO_MAX)` e `strict=True`.
- Endurecer o tipo pode transformar 201 em 400 para entrada que era aceita: entra no BC de validação do AP-16.

**Cuidados**
- Validação de **formato** fica na View (é tradução de HTTP). Invariante de **domínio** fica no Model (T-04). As duas existem; não são redundantes.
- Se o projeto já declara uma lib de validação no manifesto e não a usa, use-a — não instale outra.
- Query param também é entrada: converta com default e faixa, nunca `int()` cru.
- Autorização entra como decorator/middleware na mesma camada (`@require_auth`, `@require_role("admin")`), sem espalhar `if` pelos handlers. Emitir a credencial e classificar as rotas é a **T-16**.
- **A mensagem de erro muda de formato.** Se o baseline registrava texto plano, isso é breaking change: registre.

**Validar:** enviar tipo errado devolve 400, não 500; campo obrigatório ausente devolve 400; **cada campo numérico
do body e da query** com `NaN`, `Infinity`, `-Infinity`, `99999999999999999999` e fração (onde o campo é inteiro)
devolve 400, e o log não tem `Traceback` (`06-validacao.md` → Entradas de borda).

---

## T-10 — Hash de senha e serialização segura

**Antes**
```python
# grava e compara em texto puro
cursor.execute("INSERT INTO usuarios (senha) VALUES ('" + senha + "')")
if row["senha"] == senha: ...
```
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()     # MD5 sem salt
def to_dict(self): return {"id": self.id, "password": self.password}   # vaza o hash
```

**Depois**
```python
# models/usuario.py
from werkzeug.security import generate_password_hash, check_password_hash

class Usuario:
    def definir_senha(self, senha: str) -> None:
        if len(senha) < SENHA_MIN_LEN:
            raise ValidationError(f"senha deve ter ao menos {SENHA_MIN_LEN} caracteres")
        self.senha_hash = generate_password_hash(senha)    # salt embutido

    def verificar_senha(self, senha: str) -> bool:
        return check_password_hash(self.senha_hash, senha)  # comparação em tempo constante
```
```python
# views/serializers.py — a regra do que sai mora aqui
def usuario_publico(u) -> dict:
    return {"id": u.id, "nome": u.nome, "email": u.email, "criado_em": u.criado_em.isoformat()}
```

### Senhas legadas no banco existente

Trocar o código de gravação e de login **não mexe nas linhas que já estão no banco**. Depois da T-10 o login
passa a chamar `check_password_hash(row["senha"], senha)`; numa linha antiga `senha` ainda é `"123456"`, que
não é hash nenhum → `False` → **todo usuário que já existia perde o login**, e a senha dele continua legível
no banco. O smoke não percebe, porque o banco dele é recriado do zero pelo seed já com hash. A T-10 só está
completa com a migração das linhas existentes.

**Antes** — schema/boot só cria tabela e seed; linhas antigas ficam como estão
```python
# infra/schema.py
def inicializar(database, senha_admin):
    with database.conexao_avulsa() as conexao:
        for ddl in _DDL:
            conexao.execute(ddl)
        if conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
            ...  # seed já com hash_senha(...) — só vale para banco novo
```

**Depois** — migração idempotente no boot, logo após o DDL, numa transação
```python
# models/usuario.py — a regra "isto já é hash?" mora com a regra de hash
_PREFIXOS_HASH = ("scrypt:", "pbkdf2:")   # formato do werkzeug: "<método>$<salt>$<hash>"

def eh_hash_de_senha(valor) -> bool:
    return isinstance(valor, str) and valor.startswith(_PREFIXOS_HASH) and valor.count("$") >= 2
```
```python
# infra/schema.py
import logging

from models.usuario import eh_hash_de_senha, hash_senha

logger = logging.getLogger(__name__)

def _migrar_senhas_legadas(conexao) -> int:
    """Re-hasheia senhas gravadas em texto puro. Idempotente: linha já em hash é ignorada."""
    legadas = [
        (hash_senha(senha), id_)
        for id_, senha in conexao.execute("SELECT id, senha FROM usuarios WHERE senha IS NOT NULL")
        if not eh_hash_de_senha(senha)
    ]
    if legadas:
        conexao.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", legadas)
    return len(legadas)

def inicializar(database, senha_admin):
    with database.conexao_avulsa() as conexao:
        for ddl in _DDL:
            conexao.execute(ddl)
        conexao.execute("BEGIN")
        migradas = _migrar_senhas_legadas(conexao)
        conexao.execute("COMMIT")
        if migradas:
            logger.info("senhas legadas re-hasheadas: %d", migradas)   # conta, nunca o valor
        ...  # seed
```
```js
// Node (bcrypt): mesma forma — detecta pelo prefixo do formato, re-hasheia o resto
const ehHash = (v) => typeof v === 'string' && /^\$2[aby]\$\d{2}\$/.test(v);
const rows = await db.all('SELECT id, password FROM users WHERE password IS NOT NULL');
await db.run('BEGIN');
for (const { id, password } of rows.filter((r) => !ehHash(r.password))) {
  await db.run('UPDATE users SET password = ? WHERE id = ?', [await bcrypt.hash(password, 12), id]);
}
await db.run('COMMIT');
```

Regras da migração:
- **Texto puro é convertível:** o valor guardado *é* a senha, então `hash(valor)` produz exatamente o hash que o
  login novo espera. Não há motivo para forçar redefinição nem para deixar para "o próximo login".
- **Hash fraco (MD5/SHA1 sem salt) não é revertível.** Duas saídas, ambas mantêm o login funcionando:
  (a) *envelopar* no boot — `hash_forte(md5_guardado)`, marcado com prefixo próprio (`legacy-md5$...`), e o login
  verifica `check(hash_guardado, md5(senha))` para essas linhas e re-grava com `hash_forte(senha)` no sucesso;
  (b) re-hash no próximo login bem-sucedido, verificando o formato antigo com a função antiga só para linhas
  marcadas como legadas. Em ambas, o finding só fecha quando nenhuma linha fica com MD5/SHA1 nu.
- **Idempotente:** rodar o boot duas vezes não re-hasheia hash (o detector usa o prefixo do formato da biblioteca).
  Sem isso, o segundo boot transforma o hash em hash de hash e ninguém mais loga.
- **Transacional:** falha no meio → rollback, nenhuma linha meio migrada.
- **Detector conservador:** reconheça só o formato da biblioteca escolhida. "Tamanho > 50" ou "contém `$`" confunde
  senha longa com hash e deixa ela em texto puro.
- **Coluna lida por outro caminho:** se há outro ponto que lê a coluna (export, relatório), ele passa a ver hash — confira.
- **Aval:** a migração listada na Recommendation é aprovada no GATE junto com o finding; não é decisão separada para depois.

**Validar a migração** (`06-validacao.md` → Dado legado): suba a app refatorada sobre uma **cópia do banco
legado** salvo na Fase 1; o login com a credencial do seed antigo responde o mesmo status do baseline; nenhuma linha
de `usuarios.senha` fica fora do formato de hash; segundo boot não altera nenhuma linha.

**Cuidados**
- Nunca compare hash com `==` (timing attack). Use a função de verificação da biblioteca.
- Alternativas: `bcrypt`, `argon2-cffi`, `werkzeug.security`. Node: `bcrypt`, `argon2`, `node:crypto.scrypt`.
- Banco existente com senha legada **sempre** recebe a migração acima. Trocar só o código de gravação/login e declarar AP-04 resolvido deixa a senha em texto puro no banco e tranca para fora todo usuário antigo — o finding fica **não resolvido**.
- Serializer com allowlist de campos, nunca `to_dict()` devolvendo tudo. Campo novo no model não vaza por acidente.
- Token falso ou previsível (`fake-jwt-token-<id>`) é resolvido pela **T-16**. Se ele é ocorrência de finding CRITICAL, a troca é BC `[obrigatório]`, não sugestão.
- **Política de senha.** Quando o relatório cita senha curta (ex.: mínimo de 4 caracteres) como ocorrência de finding HIGH/CRITICAL, `SENHA_MIN_LEN` (≥ 8, constante nomeada) é aplicado no cadastro e na troca de senha, com 400 para senha curta. Isso é BC `[obrigatório]` (o que hoje dá 201 passa a dar 400) — não fica como residual. Login de usuários antigos não é afetado: a política vale para senha nova.
- Remover o campo `password` da resposta **é** breaking change. É um dos poucos que vale executar mesmo assim — registre explicitamente.

**Validar:** `rg -i "md5|sha1|password.*==" ` vazio; nenhuma resposta contém campo de senha/hash; login válido continua funcionando **em banco novo e em cópia do banco legado** (`06-validacao.md` → Dado legado); nenhuma linha da coluna de senha fora do formato de hash.

---

## T-11 — Substituir API deprecated

**Antes / Depois**
```python
datetime.utcnow()                  →  datetime.now(timezone.utc)
User.query.get(uid)                →  db.session.get(User, uid)
Task.query.filter_by(x=1).all()    →  db.session.execute(select(Task).filter_by(x=1)).scalars().all()
"total: " + str(v)                 →  f"total: {v}"
```
```js
new Buffer(x)                      →  Buffer.from(x)
url.parse(u)                       →  new URL(u)
db.all(sql, cb)                    →  await promisify(db.all.bind(db))(sql)
let x = 5  // nunca reatribuído    →  const x = 5
```

**Cuidados**
- `utcnow()` devolve datetime **naive**; `now(timezone.utc)` devolve **aware**. Comparar os dois levanta `TypeError`. Troque **todas** as ocorrências de uma vez, incluindo `default=`/`onupdate=` nos models e o seed.
- Datetime aware serializado com `.isoformat()` passa a incluir `+00:00`. O smoke não pega (status igual), mas o cliente vê diferença — registre.
- Só troque o que está de fato deprecado **na versão declarada no manifesto**.
- Onda 6: essas trocas são amplas e mecânicas. Feitas antes das estruturais, poluem o diff.

**Validar:** boot com warnings ligados (`python -W error::DeprecationWarning src/app.py`, `node --throw-deprecation src/app.js`) sem disparar nada; smoke verde.

---

## T-12 — Extrair constantes nomeadas

**Antes**
```python
if total > 10000:   desconto = total * 0.1
elif total > 5000:  desconto = total * 0.05
elif total > 1000:  desconto = total * 0.02
if data["categoria"] not in ["eletronicos", "roupas", "alimentos"]: ...
```

**Depois**
```python
# models/constantes.py
FAIXAS_DESCONTO = (          # (valor mínimo, taxa) — da maior para a menor
    (10_000, 0.10),
    (5_000,  0.05),
    (1_000,  0.02),
)
CATEGORIAS_VALIDAS = frozenset({"eletronicos", "roupas", "alimentos"})
STATUS_PEDIDO = frozenset({"pendente", "pago", "enviado", "entregue", "cancelado"})

def calcular_desconto(total: float) -> float:
    for minimo, taxa in FAIXAS_DESCONTO:
        if total > minimo:
            return round(total * taxa, 2)
    return 0.0
```

**Cuidados**
- A constante mora na camada que **detém a regra** — domínio no Model, limite de HTTP na View, config de ambiente no Config.
- Se a lista já existe em um módulo de helpers não usado (AP-14), importe de lá em vez de criar outra.
- Constante usada em um único lugar e autoexplicativa (`round(x, 2)`) não precisa de nome. Não troque um número mágico por uma constante mágica.
- Junte nesta onda a higiene do AP-21: imports mortos, `print` → `logging`, `type(x) ==` → `isinstance`, `x = x + 1` → `+=`.

**Validar:** cada valor literal de domínio aparece uma vez só; smoke verde.

---

## T-13 — Conexão e transação

**Antes**
```python
cursor.execute("INSERT INTO pedidos ...")
pedido_id = cursor.lastrowid
for item in itens:
    if produto["estoque"] < item["qtd"]:
        return {"erro": "sem estoque"}          # sai sem rollback: pedido já inserido
    cursor.execute("INSERT INTO itens_pedido ...")
    cursor.execute("UPDATE produtos SET estoque = estoque - ? ...")
conn.commit()
```

**Depois**
```python
# infra/database.py
@contextmanager
def transaction(self):
    conn = sqlite3.connect(self.path)
    conn.row_factory = sqlite3.Row
    conn.execute("BEGIN IMMEDIATE")       # trava escritores desde já
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
```
```python
# models/pedido_repository.py
def criar(self, usuario_id, itens):
    with self.db.transaction() as conn:
        pedido_id = conn.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
            (usuario_id, STATUS_INICIAL, 0),
        ).lastrowid
        for item in itens:
            afetadas = conn.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                (item.qtd, item.produto_id, item.qtd),
            ).rowcount
            if afetadas == 0:                       # decremento condicional resolve a corrida
                raise ValidationError(f"estoque insuficiente para o produto {item.produto_id}")
            conn.execute("INSERT INTO itens_pedido (...) VALUES (?, ?, ?, ?)", (...))
        return pedido_id                            # commit/rollback pelo context manager
```

**Cuidados**
- Erro dentro do bloco **levanta exceção**, não retorna dict de erro — retornar cedo pula o rollback.
- Ler estoque e depois decrementar é corrida. `UPDATE ... WHERE estoque >= ?` + checagem de `rowcount` decide atomicamente.
- SQLite precisa de `BEGIN IMMEDIATE` para travar escritores; `BEGIN` padrão é deferred.
- Node: `BEGIN`/`COMMIT`/`ROLLBACK` explícitos, com `ROLLBACK` no `catch`.
- Adicione as FKs ausentes com `ON DELETE CASCADE` — mas alterar schema exige migração do banco existente: proponha e confirme.
- A transação é aberta pelo Controller ou pelo Repository do agregado, nunca pela View.

**Validar:** forçar falha no meio do fluxo e conferir que nada foi persistido; duas requisições concorrentes não deixam estoque negativo.

---

## T-14 — Callback hell → async/await

**Antes**
```js
db.get('SELECT * FROM users WHERE email=?', [e], function (err, user) {
  if (err) return res.send('erro');
  db.run('INSERT INTO enrollments ...', [uid, cid], function (err2) {
    db.run('INSERT INTO payments ...', [this.lastID], function (err3) {
      db.run('INSERT INTO audit_logs ...', [], () => res.json({ ok: true }));
    });
  });
});
```

**Depois**
```js
// infra/db.js
const { promisify } = require('util');
function createDb(url) {
  const db = new sqlite3.Database(url);
  const run = (sql, params = []) => new Promise((resolve, reject) =>
    db.run(sql, params, function (err) {                 // function: precisa do this.lastID
      err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes });
    }));
  return { run, all: promisify(db.all.bind(db)), get: promisify(db.get.bind(db)) };
}
```
```js
// controllers/checkoutController.js
async execute({ email, courseId, card }) {
  const user = await this.users.findOrCreate(email);
  const payment = await this.gateway.charge(card, courseId);
  if (!payment.approved) throw new PaymentDeniedError(payment.reason);
  const enrollment = await this.enrollments.create(user.id, courseId);
  await this.payments.record(enrollment.id, payment);
  return { enrollmentId: enrollment.id, status: payment.status };
}
```

Contagem manual de pendências vira `Promise.all`:
```js
// antes: coursesPending--/enrPending-- e res.json quando zera (pendura para sempre se der erro)
const courses = await this.courses.listAll();
const report = await Promise.all(courses.map(c => this.buildCourseReport(c)));
```

**Cuidados**
- `db.run` precisa de `function` (não arrow) para acessar `this.lastID` — por isso ele é promisificado à mão, não com `promisify`. `db.all`/`db.get` aceitam `promisify` direto.
- Com `async/await`, `const self = this` deixa de ser necessário: arrow preserva o escopo.
- Handler async precisa de `try/catch` com `next(err)` (ou wrapper `asyncHandler`), senão a rejeição não chega ao error handler.
- `Promise.all` falha no primeiro erro. Se resultados parciais forem aceitáveis, use `Promise.allSettled`.
- Converta **um fluxo por vez**, rodando o smoke entre eles.

**Validar:** `rg "function\s*\([^)]*err"` só retorna o wrapper de promisificação; erro em query devolve 500 pelo handler central em vez de derrubar o processo; requisição nunca fica pendurada.

---

## T-15 — Mover o código para `src/`

Onda 0, nos três níveis. Layout alvo e exceções de toolchain em `04-guidelines-mvc.md` → Layout.

**Antes**
```
app.py  seed.py  database.py  models/  routes/  services/  utils/  requirements.txt  README.md
```

**Depois**
```
src/app.py  src/seed.py  src/infra/database.py  src/models/  src/routes/  src/services/  src/utils/
requirements.txt  README.md  .env.example
```
```bash
mkdir -p src
git mv app.py seed.py models routes services utils src/
```
```python
# src/config/settings.py — caminhos de projeto resolvidos a partir da raiz, não do cwd nem de src/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")
INSTANCE_PATH = str(PROJECT_ROOT / "instance")      # Flask(__name__, instance_path=INSTANCE_PATH)
```

**Cuidados**
- **Mova antes de editar.** `git mv` de arquivo intacto vira rename com 100% de similaridade; arquivo já reescrito vira delete + add e o histórico se perde no diff.
- Só movimentação e ajuste de caminho nesta onda. Renomear camada, dividir arquivo ou mudar import "já que está mexendo" vai para a onda da transformação correspondente.
- Percorra a tabela "O que quebra ao mover para `src/`" do `04-guidelines-mvc.md`: comando de boot, `.env`, `instance_path` do Flask, SQLite relativo, testes, `main` do `package.json`, Dockerfile, CI, README.
- Arquivo não rastreado pelo git (projeto sem commit inicial): `mv` comum, e registre no plano que o diff não mostrará rename.

**Validar:** `git status` mostra `R` para os arquivos movidos; a app sobe de outro diretório (`cd /tmp && python <projeto>/src/app.py`); banco continua em `instance/` na raiz; smoke idêntico ao baseline.

---

## T-16 — Emitir e exigir credencial em rotas sensíveis

Onda 5, depois da T-07 (precisa de `UnauthorizedError`/`ForbiddenError` no handler central) e da T-10 (precisa de senha com hash para o login ser confiável). Fecha o AP-05 **inteiro**: todas as rotas listadas no finding, não só as `/admin/*`.

**Antes**
```python
# /login autentica mas não emite nada — o cliente não tem como provar quem é depois
return jsonify({"mensagem": "Login OK", "usuario": usuario}), 200

app.add_url_rule("/produtos/<int:id>", "deletar_produto", deletar_produto, methods=["DELETE"])  # aberto
app.add_url_rule("/pedidos/<int:id>/status", ..., methods=["PUT"])                          # aberto

@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json()["sql"])     # SQL livre vindo do body
```
```python
token = f"fake-jwt-token-{user.id}"              # previsível, nunca validado
```

### 1. Classifique cada rota do finding

Toda rota listada no AP-05 entra em exatamente uma classe. A classificação vai para o `plano-refatoracao.md` e para o BC do relatório.

| Classe | Guard | Exemplos típicos |
|---|---|---|
| **Pública** | nenhum | `POST /login`, cadastro público, leitura de catálogo, `/health` sem segredo |
| **Autenticado** | `require_auth` | criar pedido/checkout em nome do próprio usuário |
| **Dono ou admin** | `require_owner_or_admin("<param>")` | `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`, `PUT/DELETE /users/<id>` (IDOR) |
| **Admin** | `require_role("admin")` | escrita no catálogo (`POST/PUT/DELETE /produtos`), mudança de status de pedido, listagem de todos os usuários/pedidos, relatórios financeiros, reset de banco |
| **Remover** | — (rota sai) | endpoint que executa SQL, shell ou `eval` vindo da requisição |

Regra para dúvida: lê dado pessoal de outro usuário, movimenta dinheiro, muda estado de outro usuário ou destrói dado → não é pública.

**Coerência por recurso.** Classifique o *recurso*, não a rota solta. Quando um recurso tem dono (`task.user_id`, `pedido.usuario_id`, o próprio `/users/<id>`), **toda escrita nele** — `PUT`, `PATCH` e `DELETE` — recebe a mesma classe, no mínimo "dono ou admin". Editar é tão destrutivo quanto apagar: dá para esvaziar, reatribuir ou corromper o recurso. `DELETE` restrito ao dono com `PUT` aberto a qualquer autenticado é IDOR, e o AP-05 fica **não resolvido**. Leitura pode ser mais aberta que escrita (ex.: tasks visíveis ao time), nunca o contrário. Antes de fechar a matriz, agrupe as linhas por recurso e confira que os métodos de escrita estão na mesma classe.

### 2. Emita a credencial no login

**Depois — Flask** (`itsdangerous` já vem com o Flask: nada a instalar)
```python
# services/auth_service.py
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

class AuthService:
    def __init__(self, secret_key: str, max_age: int):
        self._s = URLSafeTimedSerializer(secret_key, salt="auth")
        self._max_age = max_age

    def emitir_token(self, usuario) -> str:
        return self._s.dumps({"id": usuario.id, "tipo": usuario.tipo})

    def validar_token(self, token: str) -> dict:
        try:
            return self._s.loads(token, max_age=self._max_age)
        except (BadSignature, SignatureExpired):
            raise UnauthorizedError("token inválido ou expirado")
```
```python
# controller do login — a chave nova é aditiva, as antigas continuam iguais
return {"mensagem": "Login OK", "usuario": usuario_publico(u), "token": auth.emitir_token(u)}
```

### 3. Exija a credencial nas rotas

```python
# middlewares/auth.py
def require_auth(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            raise UnauthorizedError("credencial ausente")
        g.usuario = current_app.extensions["auth"].validar_token(header[7:])
        return fn(*a, **kw)
    return wrapper

def require_role(papel):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*a, **kw):
            if g.usuario["tipo"] != papel:
                raise ForbiddenError("acesso negado")
            return fn(*a, **kw)
        return wrapper
    return decorator

def require_owner_or_admin(param):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*a, **kw):
            if g.usuario["tipo"] != "admin" and g.usuario["id"] != kw[param]:
                raise ForbiddenError("acesso negado")
            return fn(*a, **kw)
        return wrapper
    return decorator
```
```python
# views/produto_routes.py
@bp.delete("/produtos/<int:id>")
@require_role("admin")
def deletar_produto(id): ...
```

**Depois — Express** (`jsonwebtoken` se já estiver no manifesto; senão `node:crypto`, sem dependência nova)
```js
// infra/token.js — HMAC-SHA256 assinado com segredo de env, com expiração
const crypto = require('node:crypto');
const b64 = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
const sign = (data, secret) => crypto.createHmac('sha256', secret).update(data).digest('base64url');

function issue(payload, secret, ttlSec) {
  const body = b64({ ...payload, exp: Math.floor(Date.now() / 1000) + ttlSec });
  return `${body}.${sign(body, secret)}`;
}
function verify(token, secret) {
  const [body, sig] = String(token).split('.');
  if (!body || !sig) throw new UnauthorizedError('token inválido');
  const expected = sign(body, secret);
  if (sig.length !== expected.length ||
      !crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected))) throw new UnauthorizedError('token inválido');
  const data = JSON.parse(Buffer.from(body, 'base64url').toString());
  if (data.exp < Date.now() / 1000) throw new UnauthorizedError('token expirado');
  return data;
}
```
```js
// middlewares/auth.js
const requireAuth = (req, res, next) => {
  const [scheme, token] = (req.get('Authorization') || '').split(' ');
  if (scheme !== 'Bearer' || !token) return next(new UnauthorizedError('credencial ausente'));
  try { req.user = verify(token, config.authSecret); next(); } catch (e) { next(e); }
};
const requireRole = (role) => [requireAuth, (req, res, next) =>
  req.user.role === role ? next() : next(new ForbiddenError('acesso negado'))];

router.delete('/api/users/:id', requireRole('admin'), asyncHandler(userController.remove));
```

### 4. Remova o que guard não resolve

```python
# antes: POST /admin/query executa o SQL do body
# depois: a rota não existe mais (404). Se havia uso legítimo conhecido (ex.: contagem por tabela),
# ele vira um endpoint fixo, sem SQL vindo da requisição, protegido por require_role("admin").
```
Registre no relatório como BC `[obrigatório — fecha AP-05]`: status antes → `404`.

**Cuidados**
- **Chave nova no JSON do login não é breaking change** — é aditiva. O que é breaking: rota antes aberta passando a responder 401/403. Esse BC é `[obrigatório]` porque fecha um CRITICAL.
- **Todas as rotas do finding.** Guard só nas `/admin/*` deixa o AP-05 **não resolvido**. Confira rota a rota contra a tabela de classificação.
- **Mesma checagem de dono para todas as escritas do recurso.** Quando a posse só é conhecida depois de carregar o registro (`task.user_id`), a checagem fica no serviço, num helper único (`_ensure_owner_or_admin(recurso, ator)`) chamado por update **e** delete — não duplicada, nem esquecida em um dos dois.
- O segredo de assinatura vem de env (T-01), com placeholder `CHANGE_ME` no `.env.example`. Token tem expiração (`TOKEN_MAX_AGE`, constante nomeada).
- Nunca token fixo, sequencial ou derivado só do id. Nunca comparar assinatura com `==` (use `timingSafeEqual` / a lib).
- **Papel nunca vem do body de um cadastro público.** Se o cadastro aceita `tipo`/`role`, só um admin autenticado pode atribuir papel diferente do padrão.
- Senha do admin do seed vem de env — sem ela, ninguém consegue obter o token de admin para o smoke e para a operação.
- 401 = sem credencial ou credencial inválida; 403 = credencial válida sem permissão. Não misture.
- O smoke precisa de credencial depois desta transformação: rode as duas passadas descritas em `06-validacao.md` → Smoke autenticado.

**Validar:**
- Anônimo em cada rota não pública → `401`.
- Usuário comum em rota de admin → `403`; usuário comum em recurso de outro usuário → `403` em **cada** método de escrita (`PUT`/`PATCH`/`DELETE`).
- Admin em todas as rotas → status do baseline (exceto outros BCs aprovados).
- Rota removida → `404`; `rg -n "execute\((request|req|dados|data|body)" src` vazio.
- `rg -n "fake-jwt|token\s*=\s*f?['\"]" src` vazio.
