"""Emissão e validação de token de acesso assinado (itsdangerous, já incluso no Flask)."""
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
        except (BadSignature, SignatureExpired):
            raise UnauthorizedError("Token inválido ou expirado") from None
