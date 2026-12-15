const { ValidationError } = require('../models/errors');
const { PASSWORD_MAX_LENGTH } = require('../models/constants');

const NAME_MAX_LENGTH = 100;
const EMAIL_MAX_LENGTH = 254;
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{13,19}$/;
const INTEGER_PATTERN = /^\d+$/;

const isNonEmptyString = (value, maxLength) => typeof value === 'string'
    && value.trim().length > 0 && value.length <= maxLength;

function parsePositiveInt(value) {
    const text = typeof value === 'number' ? String(value) : value;
    if (typeof text !== 'string' || !INTEGER_PATTERN.test(text)) return null;
    const number = Number(text);
    return Number.isSafeInteger(number) && number > 0 ? number : null;
}

function parseEmail(value) {
    if (typeof value !== 'string' || value.length > EMAIL_MAX_LENGTH || !EMAIL_PATTERN.test(value)) {
        throw new ValidationError('eml inválido');
    }
    return value;
}

function parseOptionalPassword(value) {
    if (value === undefined || value === null) return undefined;
    if (typeof value !== 'string' || value.length > PASSWORD_MAX_LENGTH) throw new ValidationError('pwd inválido');
    return value;
}

function checkoutInput(body) {
    const { usr, eml, pwd, c_id: courseIdRaw, card } = body;
    if (!usr || !eml || !courseIdRaw || !card) throw new ValidationError('Bad Request');

    if (!isNonEmptyString(usr, NAME_MAX_LENGTH)) throw new ValidationError('usr inválido');
    const courseId = parsePositiveInt(courseIdRaw);
    if (courseId === null) throw new ValidationError('c_id inválido');
    if (typeof card !== 'string' || !CARD_PATTERN.test(card)) throw new ValidationError('card inválido');

    return { name: usr.trim(), email: parseEmail(eml), password: parseOptionalPassword(pwd), courseId, card };
}

function loginInput(body) {
    const { eml, pwd } = body;
    if (!eml || !pwd) throw new ValidationError('Bad Request');
    return { email: parseEmail(eml), password: parseOptionalPassword(pwd) };
}

module.exports = { checkoutInput, loginInput };
