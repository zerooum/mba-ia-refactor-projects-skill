const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{13,19}$/;

const isNonEmptyString = (v) => typeof v === 'string' && v.trim() !== '';

function toPositiveInteger(v) {
    const n = typeof v === 'string' && /^\d+$/.test(v) ? Number(v) : v;
    return Number.isInteger(n) && n > 0 ? n : null;
}

function checkoutInput(body) {
    const { usr, eml, pwd, c_id: rawCourseId, card } = body;
    if (!usr || !eml || !rawCourseId || !card) return { error: 'Bad Request' };

    if (!isNonEmptyString(usr)) return { error: 'usr deve ser texto' };
    if (typeof eml !== 'string' || !EMAIL_PATTERN.test(eml)) return { error: 'eml deve ser um email válido' };
    if (pwd !== undefined && typeof pwd !== 'string') return { error: 'pwd deve ser texto' };
    const courseId = toPositiveInteger(rawCourseId);
    if (courseId === null) return { error: 'c_id deve ser um inteiro positivo' };
    if (typeof card !== 'string' || !CARD_PATTERN.test(card)) return { error: 'card deve ter de 13 a 19 dígitos' };

    return { value: { name: usr, email: eml, password: pwd, courseId, card } };
}

function loginInput(body) {
    const { email, password } = body;
    if (!isNonEmptyString(email) || !isNonEmptyString(password)) return { error: 'email e password são obrigatórios' };
    return { value: { email, password } };
}

module.exports = { checkoutInput, loginInput };
