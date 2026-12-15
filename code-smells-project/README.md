# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env        # preencha SECRET_KEY e ADMIN_SEED_PASSWORD
python src/app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configurável por `HOST`/`PORT`). O banco SQLite (`loja.db`, na raiz
do projeto) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo. O admin do seed é
`admin@loja.com`, com a senha definida em `ADMIN_SEED_PASSWORD`.

## Autenticação

`POST /login` devolve um `token`. Rotas protegidas exigem o header `Authorization: Bearer <token>`:

| Classe | Rotas |
|---|---|
| Pública | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` |
| Dono ou admin | `GET /usuarios/<id>`, `GET /pedidos/usuario/<usuario_id>`, `POST /pedidos` (`usuario_id` do body) |
| Admin | `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db` |

## Estrutura

```
src/
├── app.py          # composition root (create_app)
├── config/         # settings lidos do ambiente / .env
├── models/         # entidades, regras de domínio, repositórios (SQL parametrizado)
├── controllers/    # casos de uso
├── views/          # blueprints, serializers, validação de entrada
├── middlewares/    # auth e error handler central
└── infra/          # conexão SQLite, schema/seed, tokens, notificador
```
