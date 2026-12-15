// Composition root: monta dependências, registra middlewares e rotas, sobe o servidor.
const express = require('express');
const defaultConfig = require('./config');
const { createDb } = require('./infra/db');
const { applySchema } = require('./infra/schema');
const { seed } = require('./infra/seed');
const { createLogger } = require('./infra/logger');
const { createPaymentGateway } = require('./infra/paymentGateway');
const { hashPassword, verifyPassword } = require('./infra/password');
const { createTokenService } = require('./infra/token');
const { createUserModel } = require('./models/userModel');
const { createCourseModel } = require('./models/courseModel');
const { createEnrollmentModel } = require('./models/enrollmentModel');
const { createPaymentModel } = require('./models/paymentModel');
const { createAuditLogModel } = require('./models/auditLogModel');
const { createFinancialReportModel } = require('./models/financialReportModel');
const { createAuthController } = require('./controllers/authController');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createFinancialReportController } = require('./controllers/financialReportController');
const { createUserController } = require('./controllers/userController');
const { createRoutes } = require('./routes');
const { createAuthMiddleware } = require('./middlewares/auth');
const { createRateLimiter } = require('./middlewares/rateLimit');
const { securityHeaders } = require('./middlewares/securityHeaders');
const { createErrorHandler, notFoundHandler } = require('./middlewares/errorHandler');

async function createApp({ config = defaultConfig, logger = createLogger() } = {}) {
    const db = createDb(config.databaseUrl);
    await applySchema(db);
    await seed(db, config.seed, { hashPassword });

    const tokens = createTokenService({ secret: config.auth.secret, ttlSeconds: config.auth.tokenTtlSeconds });
    const users = createUserModel(db);
    const authController = createAuthController({ users, verifyPassword, tokens });

    const deps = {
        authController,
        checkoutController: createCheckoutController({
            db,
            users,
            courses: createCourseModel(db),
            enrollments: createEnrollmentModel(db),
            payments: createPaymentModel(db),
            auditLogs: createAuditLogModel(db),
            gateway: createPaymentGateway({ apiKey: config.paymentGatewayKey, logger }),
            hashPassword,
            auth: authController,
            logger,
        }),
        financialReportController: createFinancialReportController({
            financialReport: createFinancialReportModel(db),
        }),
        userController: createUserController({ db, users }),
        authMiddleware: createAuthMiddleware({ tokens }),
        rateLimits: {
            login: createRateLimiter(config.rateLimit),
            checkout: createRateLimiter(config.rateLimit),
        },
    };

    const app = express();
    app.disable('x-powered-by');
    app.use(securityHeaders);
    app.use(express.json({ limit: config.bodyLimit }));
    app.use(createRoutes(deps));
    app.use(notFoundHandler);
    app.use(createErrorHandler({ logger }));
    return app;
}

if (require.main === module) {
    const logger = createLogger();
    createApp({ logger })
        .then((app) => app.listen(defaultConfig.port, () => logger.info(`LMS API rodando na porta ${defaultConfig.port}`)))
        .catch((err) => {
            logger.error('falha no boot', err);
            process.exit(1);
        });
}

module.exports = { createApp };
