const fs = require('node:fs');
const path = require('node:path');

const PROJECT_ROOT = path.resolve(__dirname, '..', '..');
const ENV_FILE = path.join(PROJECT_ROOT, '.env');

if (fs.existsSync(ENV_FILE)) {
    process.loadEnvFile(ENV_FILE);
}

function required(name) {
    const value = process.env[name];
    if (!value) {
        throw new Error(`Variável de ambiente obrigatória ausente: ${name} (veja .env.example)`);
    }
    return value;
}

function integer(name, fallback) {
    const raw = process.env[name];
    if (raw === undefined || raw === '') return fallback;
    const value = Number.parseInt(raw, 10);
    if (!Number.isInteger(value)) {
        throw new Error(`Variável de ambiente ${name} deve ser inteira`);
    }
    return value;
}

const config = Object.freeze({
    projectRoot: PROJECT_ROOT,
    port: integer('PORT', 3000),
    databaseFile: process.env.DATABASE_FILE || ':memory:',
    paymentGatewayKey: required('PAYMENT_GATEWAY_KEY'),
    adminSeedPassword: required('ADMIN_SEED_PASSWORD'),
    authSecret: required('AUTH_SECRET'),
    tokenTtlSeconds: integer('TOKEN_TTL_SECONDS', 3600),
    rateLimit: Object.freeze({
        max: integer('RATE_LIMIT_MAX', 20),
        windowMs: integer('RATE_LIMIT_WINDOW_MS', 60000),
    }),
});

module.exports = { config };
