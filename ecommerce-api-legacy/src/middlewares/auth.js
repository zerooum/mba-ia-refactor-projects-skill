const { UnauthorizedError, ForbiddenError } = require('../models/errors');
const { ROLES } = require('../models/constants');

function createAuth(tokens) {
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

    const requireRole = (role) => [requireAuth, (req, res, next) => (
        req.user.role === role ? next() : next(new ForbiddenError())
    )];

    const requireOwnerOrAdmin = (param) => [requireAuth, (req, res, next) => (
        req.user.role === ROLES.ADMIN || String(req.user.id) === String(req.params[param])
            ? next()
            : next(new ForbiddenError())
    )];

    return { requireAuth, requireRole, requireOwnerOrAdmin };
}

module.exports = { createAuth };
