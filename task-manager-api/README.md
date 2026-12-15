# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas ainda contém problemas arquiteturais e de qualidade.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env        # preencha SECRET_KEY e as senhas do seed (mín. 8 caracteres)
python src/seed.py
python src/app.py
```

Configuração via variáveis de ambiente (`.env` na raiz, ver `.env.example`). `SECRET_KEY` é obrigatória.

### Autenticação

`POST /login` devolve `token`. As demais rotas, exceto `/` e `/health`, exigem `Authorization: Bearer <token>`:

| Classe | Rotas |
|---|---|
| Autenticado | `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search`, `GET /tasks/stats`, `POST /tasks`, `GET /categories` |
| Dono da task ou admin | `PUT /tasks/<id>`, `DELETE /tasks/<id>` |
| Próprio usuário ou admin | `GET/PUT/DELETE /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>` (alterar `role`/`active` exige admin) |
| Admin | `GET /users`, `POST /users`, `GET /reports/summary`, `POST/PUT/DELETE /categories` |

## Estrutura

```
src/
├── app.py          # composition root (create_app)
├── seed.py
├── config/         # settings lidas do ambiente
├── infra/          # instância do SQLAlchemy
├── models/         # entidades, regras de domínio, repositórios, erros
├── services/       # casos de uso
├── routes/         # blueprints finos + serializers
├── middlewares/    # autenticação e error handler central
└── utils/          # helpers
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.
