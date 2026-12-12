const { NotFoundError, PaymentDeniedError, ValidationError } = require('../models/errors');
const { PAYMENT_STATUS, PASSWORD_MIN_LENGTH } = require('../models/constants');

class CheckoutController {
    constructor({ db, users, courses, enrollments, payments, auditLogs, gateway, hashPassword, onCheckout }) {
        Object.assign(this, { db, users, courses, enrollments, payments, auditLogs, gateway, hashPassword, onCheckout });
    }

    async execute({ name, email, password, courseId, card }) {
        const course = await this.courses.findActiveById(courseId);
        if (!course) throw new NotFoundError("Curso não encontrado");

        const { userId, enrollmentId } = await this.db.transaction(async () => {
            const user = await this.users.findByEmail(email);
            const resolvedUserId = user ? user.id : await this.createAccount({ name, email, password });

            const status = this.gateway.charge(card);
            if (status === PAYMENT_STATUS.DENIED) throw new PaymentDeniedError();

            const newEnrollmentId = await this.enrollments.create(resolvedUserId, courseId);
            await this.payments.create(newEnrollmentId, course.price, status);
            await this.auditLogs.create(`Checkout curso ${courseId} por ${resolvedUserId}`);
            return { userId: resolvedUserId, enrollmentId: newEnrollmentId };
        });

        this.onCheckout(userId, course);
        return { enrollmentId };
    }

    /** A política de senha vale para conta nova; checkout de conta existente não pede senha (comportamento original). */
    async createAccount({ name, email, password }) {
        if (typeof password !== 'string' || password.length < PASSWORD_MIN_LENGTH) {
            throw new ValidationError(`Senha obrigatória com ao menos ${PASSWORD_MIN_LENGTH} caracteres para criar a conta`);
        }
        return this.users.create({ name, email, passwordHash: await this.hashPassword(password) });
    }
}

module.exports = { CheckoutController };
