from models.constantes import TIPO_CLIENTE
from models.errors import NotFoundError, UnauthorizedError, ValidationError
from models.usuario import Usuario
from models.usuario_repository import EMAIL_DUPLICADO


class UsuarioController:
    def __init__(self, usuarios):
        self.usuarios = usuarios

    def listar(self) -> list[Usuario]:
        return self.usuarios.listar()

    def obter(self, usuario_id: int) -> Usuario:
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, nome: str, email: str, senha: str) -> int:
        """Cadastro público: o papel é sempre cliente, nunca vem do corpo."""
        if not nome or not email or not senha:
            raise ValidationError("Nome, email e senha são obrigatórios")
        Usuario.validar_email(email)
        senha_hash = Usuario.gerar_hash(senha)
        if self.usuarios.buscar_por_email(email) is not None:
            raise ValidationError(EMAIL_DUPLICADO)
        return self.usuarios.inserir(nome, email, senha_hash, TIPO_CLIENTE)

    def autenticar(self, email: str, senha: str) -> Usuario:
        if not email or not senha:
            raise ValidationError("Email e senha são obrigatórios")
        usuario = self.usuarios.buscar_por_email(email)
        if usuario is None or not usuario.verificar_senha(senha):
            raise UnauthorizedError("Email ou senha inválidos")
        return usuario
