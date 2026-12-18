"""DDL, migrações e seed do banco, executados explicitamente pela composition root no boot."""
import logging

from config.settings import ConfigError
from models.usuario import eh_hash_de_senha, hash_senha

logger = logging.getLogger(__name__)


class MigracaoError(RuntimeError):
    """O banco existente tem dados que impedem a migração; o operador decide como corrigir."""


_DDL = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
)

_PRODUTOS_SEED = (
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
)


def _usuarios_seed(settings):
    if not settings.SEED_ADMIN_PASSWORD or not settings.SEED_CLIENT_PASSWORD:
        raise ConfigError("SEED_ADMIN_PASSWORD e SEED_CLIENT_PASSWORD são obrigatórias para semear um banco vazio")
    return (
        ("Admin", "admin@loja.com", hash_senha(settings.SEED_ADMIN_PASSWORD), "admin"),
        ("João Silva", "joao@email.com", hash_senha(settings.SEED_CLIENT_PASSWORD), "cliente"),
        ("Maria Santos", "maria@email.com", hash_senha(settings.SEED_CLIENT_PASSWORD), "cliente"),
    )


def _migrar_senhas_legadas(conexao) -> int:
    """Re-hasheia senhas gravadas em texto puro. Idempotente: linha já em hash é ignorada."""
    legadas = [
        (hash_senha(senha), usuario_id)
        for usuario_id, senha in conexao.execute("SELECT id, senha FROM usuarios WHERE senha IS NOT NULL")
        if not eh_hash_de_senha(senha)
    ]
    if legadas:
        conexao.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", legadas)
    return len(legadas)


def _migrar_email_unico(conexao) -> None:
    duplicados = [r[0] for r in conexao.execute(
        "SELECT email FROM usuarios WHERE email IS NOT NULL GROUP BY email HAVING COUNT(*) > 1")]
    if duplicados:
        raise MigracaoError(
            "usuarios.email tem valores duplicados; resolva antes de subir a aplicação: " + ", ".join(duplicados))
    conexao.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_usuarios_email ON usuarios(email)")


def inicializar(database, settings) -> None:
    with database.conexao_avulsa() as conexao:
        for ddl in _DDL:
            conexao.execute(ddl)
        conexao.execute("BEGIN")
        try:
            migradas = _migrar_senhas_legadas(conexao)
            _migrar_email_unico(conexao)
        except BaseException:
            conexao.execute("ROLLBACK")
            raise
        conexao.execute("COMMIT")
        if migradas:
            logger.info("senhas legadas re-hasheadas: %d", migradas)
        if conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
            usuarios = _usuarios_seed(settings)
            conexao.execute("BEGIN")
            conexao.executemany(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                _PRODUTOS_SEED,
            )
            conexao.executemany(
                "INSERT OR IGNORE INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                usuarios,
            )
            conexao.execute("COMMIT")
