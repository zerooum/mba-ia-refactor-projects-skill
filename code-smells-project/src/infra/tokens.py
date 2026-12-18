"""Emissão e validação do token de login (assinado com SECRET_KEY, com expiração)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from models.errors import UnauthorizedError


class TokenService:
    def __init__(self, secret_key: str, max_age: int):
        self._serializer = URLSafeTimedSerializer(secret_key, salt="auth")
        self._max_age = max_age

    def emitir(self, usuario) -> str:
        return self._serializer.dumps({"id": usuario.id, "tipo": usuario.tipo})

    def validar(self, token: str) -> dict:
        try:
            return self._serializer.loads(token, max_age=self._max_age)
        except SignatureExpired:
            raise UnauthorizedError("Token expirado")
        except BadSignature:
            raise UnauthorizedError("Token inválido")
