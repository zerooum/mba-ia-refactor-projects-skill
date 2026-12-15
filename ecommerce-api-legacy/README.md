# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

Requer Node.js >= 20.12.

```bash
npm install
cp .env.example .env   # preencha os valores CHANGE_ME
npm start
```

A aplicação sobe em `http://localhost:3000` (porta via `PORT`). O banco SQLite é em memória por padrão e carrega seeds no boot. A app falha no boot se faltar alguma variável obrigatória do `.env.example`.

## Estrutura

```
src/
├── app.js            # composition root (createApp)
├── config/           # leitura de env (.env na raiz)
├── infra/            # db promisificado + transação, schema, seed, logger, password (scrypt), token, gateway
├── models/           # acesso a dados e regras de domínio
├── controllers/      # casos de uso (checkout, login, relatório, usuários)
├── routes/           # rotas finas + validadores de entrada
└── middlewares/      # auth, validação, rate limit, headers, erros
```

## Autenticação

- `POST /api/login` com `{ "eml", "pwd" }` devolve `{ "msg", "token" }`.
- `POST /api/checkout` devolve também `token`. Para e-mail já cadastrado, `pwd` precisa estar correto.
- `GET /api/admin/financial-report` exige token de admin (`ADMIN_EMAIL` / `ADMIN_SEED_PASSWORD`).
- `DELETE /api/users/:id` exige token do próprio usuário ou de admin.

Envie `Authorization: Bearer <token>`. Exemplos em `api.http`.
