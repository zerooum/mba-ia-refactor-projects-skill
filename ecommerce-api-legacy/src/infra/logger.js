function createLogger(out = console) {
    const format = (level, message) => `${new Date().toISOString()} ${level} ${message}`;
    return {
        info: (message) => out.log(format('INFO', message)),
        warn: (message) => out.warn(format('WARN', message)),
        error: (message, err) => out.error(format('ERROR', message), err && err.stack ? `\n${err.stack}` : ''),
    };
}

module.exports = { createLogger };
