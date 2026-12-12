const express = require('express');
const { config: defaultConfig } = require('./config');
const { createDb } = require('./infra/db');
const { applySchema } = require('./infra/schema');
const { seed } = require('./infra/seed');
const { Cache } = require('./infra/cache');
const { logger } = require('./infra/logger');
const { hashPassword, verifyPassword } = require('./infra/password');
const { TokenService } = require('./infra/token');
const { FakePaymentGateway } = require('./infra/paymentGateway');
const { UserModel } = require('./models/userModel');
const { CourseModel } = require('./models/courseModel');
const { EnrollmentModel } = require('./models/enrollmentModel');
const { PaymentModel } = require('./models/paymentModel');
const { AuditLogModel } = require('./models/auditLogModel');
const { FinancialReportModel } = require('./models/financialReportModel');
const { CheckoutController } = require('./controllers/checkoutController');
const { FinancialReportController } = require('./controllers/financialReportController');
const { UserController } = require('./controllers/userController');
const { AuthController } = require('./controllers/authController');
const { createAuth } = require('./middlewares/auth');
const { rateLimit } = require('./middlewares/rateLimit');
const { securityHeaders } = require('./middlewares/securityHeaders');
const { notFound, errorHandler } = require('./middlewares/errorHandler');
const { registerRoutes } = require('./routes');

/** Composition root: monta o grafo de dependências e devolve a app pronta. */
async function createApp(config = defaultConfig) {
    const db = createDb(config.databaseFile);
    await applySchema(db);
    await seed(db, { adminPassword: config.adminSeedPassword });

    const cache = new Cache();
    const tokens = new TokenService({ secret: config.authSecret, ttlSeconds: config.tokenTtlSeconds });
    const users = new UserModel(db);

    const controllers = {
        checkoutController: new CheckoutController({
            db,
            users,
            courses: new CourseModel(db),
            enrollments: new EnrollmentModel(db),
            payments: new PaymentModel(db),
            auditLogs: new AuditLogModel(db),
            gateway: new FakePaymentGateway({ apiKey: config.paymentGatewayKey, logger }),
            hashPassword,
            onCheckout: (userId, course) => {
                logger.info(`Salvando no cache: last_checkout_${userId}`);
                cache.set(`last_checkout_${userId}`, course.title);
            },
        }),
        financialReportController: new FinancialReportController({ financialReports: new FinancialReportModel(db) }),
        userController: new UserController({ db, users }),
        authController: new AuthController({ users, verifyPassword, tokens }),
    };

    const middlewares = {
        auth: createAuth(tokens),
        checkoutLimiter: rateLimit(config.rateLimit),
        loginLimiter: rateLimit(config.rateLimit),
    };

    const app = express();
    app.disable('x-powered-by');
    app.use(securityHeaders);
    app.use(express.json());
    registerRoutes(app, controllers, middlewares);
    app.use(notFound);
    app.use(errorHandler);
    return { app, db };
}

if (require.main === module) {
    createApp()
        .then(({ app }) => {
            app.listen(defaultConfig.port, () => {
                logger.info(`LMS API rodando na porta ${defaultConfig.port}`);
            });
        })
        .catch((err) => {
            logger.error('Falha no boot', err);
            process.exit(1);
        });
}

module.exports = { createApp };
