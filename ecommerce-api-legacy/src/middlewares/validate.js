const { ValidationError } = require('../models/errors');

/**
 * `schema(body)` devolve { value } com a entrada normalizada ou { error } com a mensagem.
 * O valor normalizado substitui req.body.
 */
const validate = (schema) => (req, res, next) => {
    const { value, error } = schema(req.body || {});
    if (error) return next(new ValidationError(error));
    req.body = value;
    return next();
};

module.exports = { validate };
