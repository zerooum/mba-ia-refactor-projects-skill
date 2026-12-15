from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from models.errors import UnauthorizedError


class AuthService:
    """Emite e valida o token de acesso (assinado com SECRET_KEY, com expiração)."""

    def __init__(self, secret_key, max_age, users):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._max_age = max_age
        self._users = users

    def issue_token(self, user):
        return self._serializer.dumps({'id': user.id})

    def resolve_user(self, token):
        try:
            payload = self._serializer.loads(token, max_age=self._max_age)
        except (BadSignature, SignatureExpired):
            raise UnauthorizedError('Token inválido ou expirado')
        user = self._users.get(payload.get('id'))
        if not user or not user.active:
            raise UnauthorizedError('Token inválido ou expirado')
        return user
