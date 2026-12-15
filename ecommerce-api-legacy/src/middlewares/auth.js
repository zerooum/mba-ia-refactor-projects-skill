const { UnauthorizedError, ForbiddenError } = require('../models/errors');
const { isAdminRole } = require('../models/userModel');

function createAuthMiddleware({ tokens }) {
    const requireAuth = (req, res, next) => {
        const [scheme, token] = (req.get('Authorization') || '').split(' ');
        if (scheme !== 'Bearer' || !token) return next(new UnauthorizedError('Credencial ausente'));
        try {
            req.user = tokens.verify(token);
            return next();
        } catch (err) {
            return next(err);
        }
    };

    const requireAdmin = [requireAuth, (req, res, next) => (
        isAdminRole(req.user.role) ? next() : next(new ForbiddenError('Acesso negado'))
    )];

    const requireOwnerOrAdmin = (param) => [requireAuth, (req, res, next) => {
        const isOwner = String(req.user.id) === String(req.params[param]);
        return isOwner || isAdminRole(req.user.role) ? next() : next(new ForbiddenError('Acesso negado'));
    }];

    return { requireAuth, requireAdmin, requireOwnerOrAdmin };
}

module.exports = { createAuthMiddleware };
