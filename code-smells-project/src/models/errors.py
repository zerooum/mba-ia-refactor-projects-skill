"""Exceções de domínio. O error handler central as traduz para status HTTP."""


class DomainError(Exception):
    status = 400

    def __init__(self, mensagem: str):
        super().__init__(mensagem)
        self.mensagem = mensagem


class ValidationError(DomainError):
    status = 400


class NotFoundError(DomainError):
    status = 404


class UnauthorizedError(DomainError):
    status = 401


class ForbiddenError(DomainError):
    status = 403
