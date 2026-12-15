"""Acesso ao SQLite: uma conexão por requisição e transação explícita."""
import sqlite3
from contextlib import contextmanager

from flask import g, has_app_context

_CHAVE_G = "_conexao_sqlite"


class Database:
    def __init__(self, caminho):
        self.caminho = caminho

    def init_app(self, app):
        app.teardown_appcontext(self._fechar)

    def _nova_conexao(self):
        # isolation_level=None: autocommit por statement; transação só via transacao()
        conexao = sqlite3.connect(self.caminho, isolation_level=None)
        conexao.row_factory = sqlite3.Row
        return conexao

    def conexao(self):
        if not has_app_context():
            raise RuntimeError("Database.conexao() exige contexto de aplicação")
        if _CHAVE_G not in g:
            g._conexao_sqlite = self._nova_conexao()
        return g._conexao_sqlite

    def _fechar(self, _erro=None):
        conexao = g.pop(_CHAVE_G, None)
        if conexao is not None:
            conexao.close()

    def consultar(self, sql, params=()):
        return self.conexao().execute(sql, params).fetchall()

    def consultar_um(self, sql, params=()):
        return self.conexao().execute(sql, params).fetchone()

    def executar(self, sql, params=()):
        return self.conexao().execute(sql, params)

    @contextmanager
    def transacao(self):
        conexao = self.conexao()
        conexao.execute("BEGIN IMMEDIATE")
        try:
            yield conexao
            conexao.execute("COMMIT")
        except Exception:
            conexao.execute("ROLLBACK")
            raise

    @contextmanager
    def conexao_avulsa(self):
        """Conexão fora de requisição (bootstrap de schema/seed)."""
        conexao = self._nova_conexao()
        try:
            yield conexao
        finally:
            conexao.close()
