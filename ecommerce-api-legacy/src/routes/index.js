const { Router } = require('express');
const { createAuthRoutes } = require('./authRoutes');
const { createCheckoutRoutes } = require('./checkoutRoutes');
const { createAdminRoutes } = require('./adminRoutes');
const { createUserRoutes } = require('./userRoutes');

function createRoutes(deps) {
    const router = Router();
    router.use(createAuthRoutes({ ...deps, rateLimit: deps.rateLimits.login }));
    router.use(createCheckoutRoutes({ ...deps, rateLimit: deps.rateLimits.checkout }));
    router.use(createAdminRoutes(deps));
    router.use(createUserRoutes(deps));
    return router;
}

module.exports = { createRoutes };
