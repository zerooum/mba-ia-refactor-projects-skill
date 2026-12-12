const { Router } = require('express');
const { asyncHandler } = require('../middlewares/asyncHandler');

function userRoutes({ userController }, { auth }) {
    const router = Router();

    router.delete('/api/users/:id', auth.requireOwnerOrAdmin('id'), asyncHandler(async (req, res) => {
        await userController.remove(req.params.id);
        res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.");
    }));

    return router;
}

module.exports = { userRoutes };
