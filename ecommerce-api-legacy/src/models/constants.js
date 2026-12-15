const PAYMENT_STATUS = Object.freeze({
    PAID: 'PAID',
    DENIED: 'DENIED',
});

const ROLES = Object.freeze({
    ADMIN: 'admin',
    STUDENT: 'student',
});

const PASSWORD_MIN_LENGTH = 8;
const PASSWORD_MAX_LENGTH = 128;

module.exports = { PAYMENT_STATUS, ROLES, PASSWORD_MIN_LENGTH, PASSWORD_MAX_LENGTH };
