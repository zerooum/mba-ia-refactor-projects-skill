const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');
const { ROLES } = require('../models/constants');

function adminRoutes({ financialReportController }, { auth }) {
    const router = Router();

    router.get('/api/admin/financial-report', auth.requireRole(ROLES.ADMIN), asyncHandler(async (req, res) => {
        res.json(await financialReportController.build());
    }));

    return router;
}

module.exports = { adminRoutes };
