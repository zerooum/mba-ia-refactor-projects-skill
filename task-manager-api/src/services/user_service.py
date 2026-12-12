import re

from models.constants import ADMIN_ROLE, DEFAULT_ROLE, EMAIL_REGEX, MIN_PASSWORD_LENGTH, USER_ROLES
from models.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError
from models.user import User


def _require_body(data):
    if not isinstance(data, dict) or not data:
        raise ValidationError('Dados inválidos')


def _is_admin(actor):
    return bool(actor) and actor.get('role') == ADMIN_ROLE


class UserService:
    def __init__(self, users, tasks):
        self.users = users
        self.tasks = tasks

    def list_users(self, page=None):
        return self.users.list_with_task_counts(page)

    def get_user(self, user_id):
        user = self.users.get(user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')
        return user

    def user_tasks(self, user_id):
        self.get_user(user_id)
        return self.tasks.list_by_user(user_id)

    def create_user(self, data, actor=None):
        _require_body(data)
        name, email, password = data.get('name'), data.get('email'), data.get('password')
        role = data.get('role', DEFAULT_ROLE)
        if not name or not isinstance(name, str):
            raise ValidationError('Nome é obrigatório')
        if not email:
            raise ValidationError('Email é obrigatório')
        if not password or not isinstance(password, str):
            raise ValidationError('Senha é obrigatória')
        self._check_email_format(email)
        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
        if self.users.get_by_email(email):
            raise ConflictError('Email já cadastrado')
        if role not in USER_ROLES:
            raise ValidationError('Role inválido')
        if role != DEFAULT_ROLE and not _is_admin(actor):
            raise ForbiddenError('Apenas admin pode atribuir role diferente de user')

        user = User()
        user.name = name
        user.email = email
        user.set_password(password)
        user.role = role
        return self.users.add(user)

    def update_user(self, user_id, data, actor):
        user = self.get_user(user_id)
        _require_body(data)
        if ('role' in data or 'active' in data) and not _is_admin(actor):
            raise ForbiddenError('Apenas admin pode alterar role ou active')
        if 'name' in data:
            if not data['name'] or not isinstance(data['name'], str):
                raise ValidationError('Nome é obrigatório')
            user.name = data['name']
        if 'email' in data:
            self._check_email_format(data['email'])
            existing = self.users.get_by_email(data['email'])
            if existing and existing.id != user_id:
                raise ConflictError('Email já cadastrado')
            user.email = data['email']
        if 'password' in data:
            if not isinstance(data['password'], str) or len(data['password']) < MIN_PASSWORD_LENGTH:
                raise ValidationError('Senha muito curta')
            user.set_password(data['password'])
        if 'role' in data:
            if data['role'] not in USER_ROLES:
                raise ValidationError('Role inválido')
            user.role = data['role']
        if 'active' in data:
            if not isinstance(data['active'], bool):
                raise ValidationError('Campo active inválido')
            user.active = data['active']
        self.users.save()
        return user

    def delete_user(self, user_id):
        user = self.get_user(user_id)
        self.tasks.delete_by_user(user_id)
        self.users.delete(user)

    def authenticate(self, data):
        _require_body(data)
        email, password = data.get('email'), data.get('password')
        if not email or not password:
            raise ValidationError('Email e senha são obrigatórios')
        user = self.users.get_by_email(email)
        if not user or not user.check_password(password):
            raise UnauthorizedError('Credenciais inválidas')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        if user.has_legacy_hash():
            user.set_password(password)  # migra hash MD5 legado no primeiro login válido
            self.users.save()
        return user

    @staticmethod
    def _check_email_format(email):
        if not isinstance(email, str) or not re.match(EMAIL_REGEX, email):
            raise ValidationError('Email inválido')
