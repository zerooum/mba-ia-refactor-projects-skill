const fs = require('node:fs');
const path = require('node:path');
const { parseEnv } = require('node:util');

const PROJECT_ROOT = path.resolve(__dirname, '..', '..');

const DEFAULT_PORT = 3000;
const DEFAULT_TOKEN_TTL_SECONDS = 3600;
const DEFAULT_RATE_LIMIT_WINDOW_MS = 60000;
const DEFAULT_RATE_LIMIT_MAX = 20;
const DEFAULT_BODY_LIMIT = '10kb';

// Carrega <raiz>/.env sem sobrescrever variáveis já definidas no ambiente.
function loadEnvFile(file) {
    if (!fs.existsSync(file)) return;
    const parsed = parseEnv(fs.readFileSync(file, 'utf8'));
    for (const [key, value] of Object.entries(parsed)) {
        if (process.env[key] === undefined) process.env[key] = value;
    }
}

function required(name) {
    const value = process.env[name];
    if (!value) throw new Error(`Variável de ambiente obrigatória ausente: ${name} (veja .env.example)`);
    return value;
}

function positiveInt(name, fallback) {
    const value = Number(process.env[name] ?? fallback);
    if (!Number.isSafeInteger(value) || value <= 0) throw new Error(`Variável de ambiente inválida: ${name}`);
    return value;
}

function resolveDatabaseUrl(url) {
    if (!url || url === ':memory:') return ':memory:';
    return path.isAbsolute(url) ? url : path.join(PROJECT_ROOT, url);
}

loadEnvFile(path.join(PROJECT_ROOT, '.env'));

const config = Object.freeze({
    port: positiveInt('PORT', DEFAULT_PORT),
    databaseUrl: resolveDatabaseUrl(process.env.DATABASE_URL),
    bodyLimit: process.env.BODY_LIMIT || DEFAULT_BODY_LIMIT,
    paymentGatewayKey: required('PAYMENT_GATEWAY_KEY'),
    auth: Object.freeze({
        secret: required('AUTH_SECRET'),
        tokenTtlSeconds: positiveInt('TOKEN_TTL_SECONDS', DEFAULT_TOKEN_TTL_SECONDS),
    }),
    rateLimit: Object.freeze({
        windowMs: positiveInt('RATE_LIMIT_WINDOW_MS', DEFAULT_RATE_LIMIT_WINDOW_MS),
        max: positiveInt('RATE_LIMIT_MAX', DEFAULT_RATE_LIMIT_MAX),
    }),
    seed: Object.freeze({
        studentPassword: required('SEED_STUDENT_PASSWORD'),
        adminEmail: required('ADMIN_EMAIL'),
        adminPassword: required('ADMIN_SEED_PASSWORD'),
    }),
});

module.exports = config;
