"""Casos de uso de usuário: cadastro, consulta e autenticação."""
import logging

from models.errors import NotFoundError, UnauthorizedError, ValidationError
from models.usuario import Usuario, hash_senha

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuarios):
        self.usuarios = usuarios

    def listar(self, limite: int = -1, offset: int = 0) -> list[Usuario]:
        return self.usuarios.listar(limite, offset)

    def obter(self, usuario_id: int) -> Usuario:
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if usuario is None:
            raise NotFoundError("Usuário não encontrado")
        return usuario

    def criar(self, nome, email, senha) -> int:
        Usuario.validar_senha(senha)
        if self.usuarios.buscar_por_email(email) is not None:
            raise ValidationError("Email já cadastrado")
        usuario_id = self.usuarios.inserir(nome, email, hash_senha(senha))
        logger.info("Usuário criado: id %s", usuario_id)
        return usuario_id

    def autenticar(self, email, senha) -> Usuario:
        usuario = self.usuarios.buscar_por_email(email)
        if usuario is None or not usuario.verificar_senha(senha):
            logger.info("Login falhou")
            raise UnauthorizedError("Email ou senha inválidos")
        logger.info("Login bem-sucedido: id %s", usuario.id)
        return usuario
