"""Acesso ao SQLite: uma conexão por requisição (flask.g) e transações explícitas."""
import sqlite3
from contextlib import contextmanager

from flask import g

_CHAVE_CONEXAO = "db_conexao"


class Database:
    def __init__(self, caminho: str):
        self.caminho = caminho

    def _abrir(self) -> sqlite3.Connection:
        # isolation_level=None: autocommit; escrita composta usa transacao() explicitamente
        conexao = sqlite3.connect(self.caminho, isolation_level=None, timeout=10)
        conexao.row_factory = sqlite3.Row
        return conexao

    def init_app(self, app) -> None:
        app.teardown_appcontext(self.fechar)

    def conexao(self) -> sqlite3.Connection:
        if _CHAVE_CONEXAO not in g:
            setattr(g, _CHAVE_CONEXAO, self._abrir())
        return getattr(g, _CHAVE_CONEXAO)

    def fechar(self, _erro=None) -> None:
        conexao = g.pop(_CHAVE_CONEXAO, None)
        if conexao is not None:
            conexao.close()

    def query(self, sql: str, params=()) -> list[sqlite3.Row]:
        return self.conexao().execute(sql, params).fetchall()

    def query_one(self, sql: str, params=()) -> sqlite3.Row | None:
        return self.conexao().execute(sql, params).fetchone()

    def execute(self, sql: str, params=()) -> sqlite3.Cursor:
        return self.conexao().execute(sql, params)

    @contextmanager
    def transacao(self):
        """BEGIN IMMEDIATE trava escritores desde já; exceção no bloco faz ROLLBACK."""
        conexao = self.conexao()
        conexao.execute("BEGIN IMMEDIATE")
        try:
            yield conexao
        except BaseException:
            conexao.execute("ROLLBACK")
            raise
        conexao.execute("COMMIT")

    @contextmanager
    def conexao_avulsa(self):
        """Conexão fora de requisição (boot, migração)."""
        conexao = self._abrir()
        try:
            yield conexao
        finally:
            conexao.close()
