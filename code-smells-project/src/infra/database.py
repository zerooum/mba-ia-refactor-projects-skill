"""Acesso ao SQLite: uma conexão por requisição (flask.g) e transação explícita."""
import sqlite3
from contextlib import contextmanager

from flask import g


class Database:
    def __init__(self, path: str):
        self.path = path

    def conectar(self) -> sqlite3.Connection:
        # isolation_level=None: autocommit por statement; transações são abertas explicitamente
        conn = sqlite3.connect(self.path, isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    def init_app(self, app) -> None:
        app.teardown_appcontext(self.fechar)

    def conexao(self) -> sqlite3.Connection:
        if "db_conn" not in g:
            g.db_conn = self.conectar()
        return g.db_conn

    def fechar(self, _exc=None) -> None:
        conn = g.pop("db_conn", None)
        if conn is not None:
            conn.close()

    def consultar(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return self.conexao().execute(sql, params).fetchall()

    def consultar_um(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        return self.conexao().execute(sql, params).fetchone()

    def executar(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.conexao().execute(sql, params)

    @contextmanager
    def transacao(self):
        """BEGIN IMMEDIATE trava escritores; qualquer exceção desfaz tudo."""
        conn = self.conexao()
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
