const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { validate } = require('../middlewares/validate');
const { loginInput } = require('./validators');

function createAuthRoutes({ authController, rateLimit }) {
    const router = Router();

    router.post('/api/login', rateLimit, validate(loginInput), asyncHandler(async (req, res) => {
        const { token } = await authController.login(req.body);
        res.status(200).json({ msg: 'Sucesso', token });
    }));

    return router;
}

module.exports = { createAuthRoutes };
