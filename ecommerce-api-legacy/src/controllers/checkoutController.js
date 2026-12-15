const { NotFoundError, PaymentDeniedError } = require('../models/errors');
const { isPaid } = require('../models/paymentModel');
const { assertPasswordPolicy } = require('../models/userModel');
const { ROLES } = require('../models/constants');

function createCheckoutController({
    db, users, courses, enrollments, payments, auditLogs, gateway, hashPassword, auth, logger,
}) {
    return {
        async checkout({ name, email, password, courseId, card }) {
            const course = await courses.findActiveById(courseId);
            if (!course) throw new NotFoundError('Curso não encontrado');

            // E-mail já cadastrado: só compra quem prova ser o dono da conta.
            const existingUser = await users.findByEmail(email);
            if (existingUser) {
                await auth.authenticate(existingUser, password);
            } else {
                assertPasswordPolicy(password);
            }
            const passwordHash = existingUser ? null : await hashPassword(password);

            const charge = await gateway.charge({ card, amount: course.price });
            if (!isPaid(charge.status)) throw new PaymentDeniedError('Pagamento recusado');

            const result = await db.transaction(async () => {
                const userId = existingUser
                    ? existingUser.id
                    : await users.create({ name, email, passwordHash });
                const enrollmentId = await enrollments.create(userId, courseId);
                await payments.create({ enrollmentId, amount: course.price, status: charge.status });
                await auditLogs.record(`Checkout curso ${courseId} por ${userId}`);
                return { userId, enrollmentId };
            });

            logger.info(`Checkout concluído: usuário ${result.userId}, curso "${course.title}"`);
            const role = existingUser ? existingUser.role : ROLES.STUDENT;
            return { enrollmentId: result.enrollmentId, token: auth.issueToken({ id: result.userId, role }) };
        },
    };
}

module.exports = { createCheckoutController };
