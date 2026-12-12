const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });
const ROLES = Object.freeze({ ADMIN: 'admin', STUDENT: 'student' });
const COURSE_ACTIVE = 1;
const PASSWORD_MIN_LENGTH = 8;
const UNKNOWN_STUDENT = 'Unknown';

module.exports = { PAYMENT_STATUS, ROLES, COURSE_ACTIVE, PASSWORD_MIN_LENGTH, UNKNOWN_STUDENT };
