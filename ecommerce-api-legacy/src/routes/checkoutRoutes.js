const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { validate } = require('../middlewares/validate');
const { checkoutInput } = require('./validators');

function checkoutRoutes({ checkoutController }, { checkoutLimiter }) {
    const router = Router();

    router.post('/api/checkout', checkoutLimiter, validate(checkoutInput), asyncHandler(async (req, res) => {
        const { enrollmentId } = await checkoutController.execute(req.body);
        res.status(200).json({ msg: "Sucesso", enrollment_id: enrollmentId });
    }));

    return router;
}

module.exports = { checkoutRoutes };
