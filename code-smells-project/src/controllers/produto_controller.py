"""Casos de uso de produto."""
import logging

from models.errors import NotFoundError
from models.produto import Produto

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produtos):
        self.produtos = produtos

    def listar(self, limite: int = -1, offset: int = 0) -> list[Produto]:
        return self.produtos.listar(limite, offset)

    def obter(self, produto_id: int) -> Produto:
        produto = self.produtos.buscar_por_id(produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado")
        return produto

    def buscar(self, termo, categoria, preco_min, preco_max) -> list[Produto]:
        return self.produtos.buscar(termo, categoria, preco_min, preco_max)

    def criar(self, nome, descricao, preco, estoque, categoria) -> int:
        Produto.validar(nome, preco, estoque, categoria)
        produto_id = self.produtos.inserir(nome, descricao, preco, estoque, categoria)
        logger.info("Produto criado com ID: %s", produto_id)
        return produto_id

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria) -> None:
        self.obter(produto_id)
        Produto.validar(nome, preco, estoque, categoria)
        self.produtos.atualizar(produto_id, nome, descricao, preco, estoque, categoria)

    def remover(self, produto_id: int) -> None:
        self.obter(produto_id)
        self.produtos.remover(produto_id)
        logger.info("Produto %s deletado", produto_id)
