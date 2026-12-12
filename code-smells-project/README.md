# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env        # preencha SECRET_KEY, ADMIN_SEED_PASSWORD e CLIENTE_SEED_PASSWORD
python src/app.py
```

A aplicação sobe em `http://localhost:5000` (porta via `PORT`). O banco SQLite (`loja.db`, na raiz do projeto) é criado automaticamente no primeiro boot, com produtos e usuários de exemplo; as senhas do seed vêm do `.env`.

## Autenticação

`POST /login` devolve um `token`. Rotas não públicas exigem `Authorization: Bearer <token>`:

- **Públicas:** `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/<id>`, `GET /produtos/busca`, `POST /usuarios`, `POST /login`
- **Dono ou admin:** `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`, `POST /pedidos` (`usuario_id` do próprio token)
- **Admin:** `GET /usuarios`, `POST/PUT/DELETE /produtos`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`

## Estrutura

```
src/
├── app.py            # composition root (create_app)
├── config/           # settings lidos do ambiente
├── models/           # entidades, repositórios (SQL parametrizado), constantes, erros de domínio
├── controllers/      # casos de uso
├── views/            # blueprints, validação de entrada, serializers
├── middlewares/      # error handler central, guards de autenticação
└── infra/            # conexão SQLite por request, schema/seed, tokens, notificador
```
