from models.errors import NotFoundError
from models.produto import Produto


class ProdutoController:
    def __init__(self, produtos):
        self.produtos = produtos

    def listar(self) -> list[Produto]:
        return self.produtos.listar()

    def obter(self, produto_id: int) -> Produto:
        produto = self.produtos.buscar_por_id(produto_id)
        if produto is None:
            raise NotFoundError("Produto não encontrado")
        return produto

    def buscar(self, termo: str, categoria: str | None, preco_min: float | None,
               preco_max: float | None) -> list[Produto]:
        return self.produtos.buscar(termo, categoria, preco_min, preco_max)

    def criar(self, nome: str, descricao: str, preco: float, estoque: int, categoria: str) -> int:
        Produto(None, nome, descricao, preco, estoque, categoria).validar()
        return self.produtos.inserir(nome, descricao, preco, estoque, categoria)

    def atualizar(self, produto_id: int, nome: str, descricao: str, preco: float, estoque: int,
                  categoria: str) -> None:
        self.obter(produto_id)
        Produto(produto_id, nome, descricao, preco, estoque, categoria).validar()
        self.produtos.atualizar(produto_id, nome, descricao, preco, estoque, categoria)

    def remover(self, produto_id: int) -> None:
        self.obter(produto_id)
        self.produtos.remover(produto_id)
