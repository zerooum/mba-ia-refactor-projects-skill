"""DDL e seed. Executado explicitamente pela factory, nunca no import."""
import logging
import sqlite3

log = logging.getLogger(__name__)

DDL = (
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

PRODUTOS_SEED = [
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
]


def inicializar(conn: sqlite3.Connection, admin_senha: str | None, cliente_senha: str | None,
                proteger_senha=lambda s: s) -> None:
    """Cria as tabelas e, com o banco vazio, popula o seed.

    `proteger_senha` transforma a senha antes de gravar (hash, a partir da onda de segurança).
    """
    for ddl in DDL:
        conn.execute(ddl)
    try:
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_usuarios_email ON usuarios(email)")
    except sqlite3.IntegrityError:
        log.warning("usuarios.email tem duplicatas no banco existente; índice UNIQUE não criado")

    if conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] > 0:
        return

    if not admin_senha or not cliente_senha:
        raise RuntimeError("ADMIN_SEED_PASSWORD e CLIENTE_SEED_PASSWORD são obrigatórias para criar o seed")

    conn.execute("BEGIN IMMEDIATE")
    conn.executemany(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        PRODUTOS_SEED,
    )
    conn.executemany(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        [
            ("Admin", "admin@loja.com", proteger_senha(admin_senha), "admin"),
            ("João Silva", "joao@email.com", proteger_senha(cliente_senha), "cliente"),
            ("Maria Santos", "maria@email.com", proteger_senha(cliente_senha), "cliente"),
        ],
    )
    conn.execute("COMMIT")
