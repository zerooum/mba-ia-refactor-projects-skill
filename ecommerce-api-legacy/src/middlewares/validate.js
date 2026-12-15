// Substitui req.body pela versão validada/normalizada; ValidationError vira 400 no handler central.
const validate = (parse) => (req, res, next) => {
    try {
        req.body = parse(req.body ?? {});
        return next();
    } catch (err) {
        return next(err);
    }
};

module.exports = { validate };
