# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # defina SECRET_KEY, SEED_ADMIN_PASSWORD e SEED_CLIENT_PASSWORD
python src/app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (`HOST`/`PORT` no `.env`). O banco SQLite (`DB_PATH`, padrão
`loja.db` na raiz do projeto) é criado no primeiro boot, já com produtos e usuários de exemplo. Um banco
existente é migrado no boot: senhas em texto puro são re-hasheadas e `usuarios.email` ganha índice `UNIQUE`
(o boot aborta listando os emails se houver duplicados).

## Autenticação

`POST /login` devolve `token`; envie-o em `Authorization: Bearer <token>`.

| Rotas | Acesso |
|---|---|
| `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` | público |
| `POST /pedidos` (para o próprio `usuario_id`), `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>` | dono ou admin |
| `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db` | admin |

`GET /produtos`, `GET /usuarios` e `GET /pedidos` aceitam `limit` (1–500, padrão 100) e `offset`.
`POST /login` é limitado por IP (`LOGIN_RATE_LIMIT`). CORS só libera as origens de `CORS_ORIGINS`.

## Estrutura

```
src/
├── app.py          # composition root (create_app)
├── config/         # settings lidos do ambiente
├── infra/          # conexão SQLite por request, schema/migrações/seed, tokens, notificador
├── models/         # entidades, regras de domínio, repositórios, erros
├── controllers/    # casos de uso
├── views/          # blueprints, serializers, validadores de entrada
└── middlewares/    # auth, erro central, rate limit
```
