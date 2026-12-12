# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

Requer Node.js >= 20.12.

```bash
npm install
cp .env.example .env   # preencha os valores CHANGE_ME
npm start
```

A aplicação sobe em `http://localhost:3000` (`PORT`). O banco SQLite é em memória por padrão
(`DATABASE_FILE`) e carrega seeds automaticamente no boot. O usuário seed
`leonan@fullcycle.com.br` é admin, com a senha definida em `ADMIN_SEED_PASSWORD`.

## Autenticação

`POST /api/login` com `{"email", "password"}` devolve `{"token"}`. Envie-o como
`Authorization: Bearer <token>`.

| Rota | Acesso |
|---|---|
| `POST /api/checkout` | pública (rate limit por IP) |
| `POST /api/login` | pública (rate limit por IP) |
| `GET /api/admin/financial-report` | admin |
| `DELETE /api/users/:id` | o próprio usuário ou admin |

Erros respondem `{"error": "<mensagem>"}`.

## Estrutura

```
src/
├── app.js            # composition root
├── config/           # leitura de env vars
├── infra/            # db, schema, seed, password, token, cache, logger, gateway
├── models/           # repositórios, constantes, erros de domínio
├── controllers/      # casos de uso
├── routes/           # rotas finas + validação de formato
└── middlewares/      # auth, validação, rate limit, headers, erros
```

Exemplos de requisições estão em `api.http`. Relatório da auditoria em `reports/`.
