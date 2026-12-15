"""Exceções de domínio. O error handler central as traduz para HTTP."""


class DomainError(Exception):
    status = 400


class ValidacaoError(DomainError):
    status = 400


class NaoEncontradoError(DomainError):
    status = 404


class ConflitoError(DomainError):
    status = 409


class NaoAutorizadoError(DomainError):
    status = 401


class ProibidoError(DomainError):
    status = 403
