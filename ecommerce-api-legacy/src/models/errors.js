class DomainError extends Error {
    constructor(message, status = 400) {
        super(message);
        this.name = this.constructor.name;
        this.status = status;
    }
}

class ValidationError extends DomainError {
    constructor(message) { super(message, 400); }
}

class PaymentDeniedError extends DomainError {
    constructor(message = 'Pagamento recusado') { super(message, 400); }
}

class UnauthorizedError extends DomainError {
    constructor(message = 'Não autenticado') { super(message, 401); }
}

class ForbiddenError extends DomainError {
    constructor(message = 'Acesso negado') { super(message, 403); }
}

class NotFoundError extends DomainError {
    constructor(message = 'Não encontrado') { super(message, 404); }
}

module.exports = {
    DomainError, ValidationError, PaymentDeniedError, UnauthorizedError, ForbiddenError, NotFoundError,
};
