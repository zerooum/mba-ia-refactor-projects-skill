const { checkoutRoutes } = require('./checkoutRoutes');
const { authRoutes } = require('./authRoutes');
const { adminRoutes } = require('./adminRoutes');
const { userRoutes } = require('./userRoutes');

function registerRoutes(app, controllers, middlewares) {
    app.use(checkoutRoutes(controllers, middlewares));
    app.use(authRoutes(controllers, middlewares));
    app.use(adminRoutes(controllers, middlewares));
    app.use(userRoutes(controllers, middlewares));
}

module.exports = { registerRoutes };
