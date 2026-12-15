"""Emissão e validação de token assinado (itsdangerous, já dependência do Flask)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from models.errors import NaoAutorizadoError


class TokenService:
    def __init__(self, secret_key, max_age):
        self._serializer = URLSafeTimedSerializer(secret_key, salt="auth")
        self._max_age = max_age

    def emitir(self, usuario):
        return self._serializer.dumps({"id": usuario.id, "tipo": usuario.tipo})

    def validar(self, token):
        try:
            return self._serializer.loads(token, max_age=self._max_age)
        except (BadSignature, SignatureExpired):
            raise NaoAutorizadoError("Token inválido ou expirado")
