const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { validate } = require('../middlewares/validate');
const { loginInput } = require('./validators');

function authRoutes({ authController }, { loginLimiter }) {
    const router = Router();

    router.post('/api/login', loginLimiter, validate(loginInput), asyncHandler(async (req, res) => {
        res.status(200).json(await authController.login(req.body));
    }));

    return router;
}

module.exports = { authRoutes };
