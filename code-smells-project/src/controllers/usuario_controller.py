from models.constantes import TIPO_CLIENTE
from models.errors import ConflitoError, NaoEncontradoError
from models.usuario import hash_senha, validar_politica_senha


class UsuarioController:
    def __init__(self, repo):
        self.repo = repo

    def listar(self):
        return self.repo.listar()

    def obter(self, usuario_id):
        usuario = self.repo.buscar_por_id(usuario_id)
        if usuario is None:
            raise NaoEncontradoError("Usuário não encontrado")
        return usuario

    def cadastrar(self, nome, email, senha):
        """Cadastro público: papel é sempre cliente."""
        validar_politica_senha(senha)
        if self.repo.buscar_por_email(email) is not None:
            raise ConflitoError("Email já cadastrado")
        return self.repo.inserir(nome, email, hash_senha(senha), TIPO_CLIENTE)

    def autenticar(self, email, senha):
        """Usuário cujas credenciais conferem, ou None."""
        usuario = self.repo.buscar_por_email(email)
        if usuario is not None and usuario.verificar_senha(senha):
            return usuario
        return None
