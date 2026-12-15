import logging

from models.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError
from models.user import DEFAULT_ROLE, MIN_PASSWORD_LENGTH, VALID_ROLES, User
from utils.helpers import validate_email

log = logging.getLogger(__name__)

ADMIN_ONLY_FIELDS = ('role', 'active')
PASSWORD_TOO_SHORT = f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres'


class UserService:
    def __init__(self, users, tasks):
        self.users = users
        self.tasks = tasks

    def list_users_with_task_count(self):
        counts = self.tasks.count_by_user()
        return [(u, counts.get(u.id, 0)) for u in self.users.list_all()]

    def get_user(self, user_id):
        user = self.users.get(user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')
        return user

    def get_user_tasks(self, user_id):
        self.get_user(user_id)
        return self.tasks.list_by_user(user_id)

    def create_user(self, data):
        if not data:
            raise ValidationError('Dados inválidos')

        name = data.get('name')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', DEFAULT_ROLE)

        if not name:
            raise ValidationError('Nome é obrigatório')
        if not email:
            raise ValidationError('Email é obrigatório')
        if not password:
            raise ValidationError('Senha é obrigatória')
        if not validate_email(email):
            raise ValidationError('Email inválido')
        self._validate_password(password)
        if self.users.get_by_email(email):
            raise ConflictError('Email já cadastrado')
        if role not in VALID_ROLES:
            raise ValidationError('Role inválido')

        user = User()
        user.name = name
        user.email = email
        user.set_password(password)
        user.role = role
        self.users.add(user)
        self.users.commit()
        log.info('Usuário criado: %s - %s', user.id, user.name)
        return user

    def update_user(self, user_id, data, actor):
        user = self.get_user(user_id)
        if not data:
            raise ValidationError('Dados inválidos')
        if any(field in data for field in ADMIN_ONLY_FIELDS) and not actor.is_admin():
            raise ForbiddenError('Acesso negado')

        if 'name' in data:
            if not isinstance(data['name'], str) or not data['name'].strip():
                raise ValidationError('Nome é obrigatório')
            user.name = data['name']
        if 'email' in data:
            if not validate_email(data['email']):
                raise ValidationError('Email inválido')
            existing = self.users.get_by_email(data['email'])
            if existing and existing.id != user_id:
                raise ConflictError('Email já cadastrado')
            user.email = data['email']
        if 'password' in data:
            self._validate_password(data['password'])
            user.set_password(data['password'])
        if 'role' in data:
            if data['role'] not in VALID_ROLES:
                raise ValidationError('Role inválido')
            user.role = data['role']
        if 'active' in data:
            if not isinstance(data['active'], bool):
                raise ValidationError('Campo active deve ser booleano')
            user.active = data['active']

        self.users.commit()
        return user

    def delete_user(self, user_id):
        user = self.get_user(user_id)
        self.tasks.delete_by_user(user_id)
        self.users.delete(user)
        self.users.commit()
        log.info('Usuário deletado: %s', user_id)

    def authenticate(self, data):
        if not data:
            raise ValidationError('Dados inválidos')
        email = data.get('email')
        password = data.get('password')
        if not email or not password:
            raise ValidationError('Email e senha são obrigatórios')
        user = self.users.get_by_email(email)
        if not user or not user.check_password(password):
            raise UnauthorizedError('Credenciais inválidas')
        if not user.active:
            raise ForbiddenError('Usuário inativo')
        if user.has_legacy_password_hash():
            user.set_password(password)
            self.users.commit()
            log.info('Hash de senha legado migrado: usuário %s', user.id)
        return user

    @staticmethod
    def _validate_password(password):
        if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(PASSWORD_TOO_SHORT)
