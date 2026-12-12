from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from models.errors import UnauthorizedError


class AuthService:
    """Emite e valida o token assinado devolvido pelo /login."""

    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt='auth-token')
        self._max_age = max_age

    def issue_token(self, user):
        return self._serializer.dumps({'id': user.id, 'role': user.role})

    def validate_token(self, token):
        try:
            return self._serializer.loads(token, max_age=self._max_age)
        except (BadSignature, SignatureExpired):
            raise UnauthorizedError('Token inválido ou expirado')
