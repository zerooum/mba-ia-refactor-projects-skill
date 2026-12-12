# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env      # preencha SECRET_KEY e as senhas SEED_*_PASSWORD (mín. 8 caracteres)
python src/seed.py
python src/app.py
```

A aplicação sobe em `http://localhost:5000` (host/porta/debug via `.env`). O banco SQLite fica em
`instance/tasks.db` na raiz do projeto, qualquer que seja o diretório de trabalho. O `src/seed.py`
popula usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**.

## Autenticação

`POST /login` devolve `token`; envie-o como `Authorization: Bearer <token>`. Públicas: `GET /`,
`GET /health`, `POST /login` e `POST /users` (cadastro só com `role=user`; outro role exige admin).
Demais rotas exigem token; listagem/remoção de usuários, `/reports/summary` e escrita em
`/categories` exigem admin; `/users/<id>`, `/users/<id>/tasks` e `/reports/user/<id>` exigem ser o
próprio usuário ou admin; `PUT` e `DELETE /tasks/<id>` exigem ser o responsável pela task ou admin.

## Estrutura

```
src/
├── app.py            # composition root (create_app)
├── seed.py
├── config/           # settings lidas do ambiente
├── infra/            # extensão SQLAlchemy
├── models/           # entidades, repositórios, constantes, erros de domínio
├── services/         # regra de negócio (controllers)
├── routes/           # blueprints finos + serializers (views)
└── middlewares/      # error handler, auth, rate limit
```
