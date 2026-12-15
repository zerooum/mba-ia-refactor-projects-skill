from models.errors import NaoEncontradoError
from models.produto import validar_produto


class ProdutoController:
    def __init__(self, repo):
        self.repo = repo

    def listar(self):
        return self.repo.listar()

    def obter(self, produto_id):
        produto = self.repo.buscar_por_id(produto_id)
        if produto is None:
            raise NaoEncontradoError("Produto não encontrado")
        return produto

    def buscar(self, termo, categoria=None, preco_min=None, preco_max=None):
        return self.repo.buscar(termo, categoria, preco_min, preco_max)

    def criar(self, nome, descricao, preco, estoque, categoria):
        validar_produto(nome, preco, estoque, categoria)
        return self.repo.inserir(nome, descricao, preco, estoque, categoria)

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        self.obter(produto_id)
        validar_produto(nome, preco, estoque, categoria)
        self.repo.atualizar(produto_id, nome, descricao, preco, estoque, categoria)

    def remover(self, produto_id):
        self.obter(produto_id)
        self.repo.remover(produto_id)
