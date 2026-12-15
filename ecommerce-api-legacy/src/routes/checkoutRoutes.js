const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { validate } = require('../middlewares/validate');
const { checkoutInput } = require('./validators');

function createCheckoutRoutes({ checkoutController, rateLimit }) {
    const router = Router();

    router.post('/api/checkout', rateLimit, validate(checkoutInput), asyncHandler(async (req, res) => {
        const { enrollmentId, token } = await checkoutController.checkout(req.body);
        res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId, token });
    }));

    return router;
}

module.exports = { createCheckoutRoutes };
