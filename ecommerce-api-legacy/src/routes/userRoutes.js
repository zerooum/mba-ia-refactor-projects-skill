const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

function createUserRoutes({ userController, authMiddleware }) {
    const router = Router();

    router.delete('/api/users/:id', authMiddleware.requireOwnerOrAdmin('id'), asyncHandler(async (req, res) => {
        await userController.remove(req.params.id);
        res.send('Usuário deletado');
    }));

    return router;
}

module.exports = { createUserRoutes };
