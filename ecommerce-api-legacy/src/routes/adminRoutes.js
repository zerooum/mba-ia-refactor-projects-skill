const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

function createAdminRoutes({ financialReportController, authMiddleware }) {
    const router = Router();

    router.get('/api/admin/financial-report', authMiddleware.requireAdmin, asyncHandler(async (req, res) => {
        res.json(await financialReportController.getReport());
    }));

    return router;
}

module.exports = { createAdminRoutes };
