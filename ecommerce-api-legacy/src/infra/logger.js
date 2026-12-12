/** Logger mínimo com nível e timestamp; ponto único para trocar por pino/winston. */
function write(stream, level, message, extra) {
    const line = `${new Date().toISOString()} ${level} ${message}`;
    if (extra === undefined) stream.write(`${line}\n`);
    else stream.write(`${line} ${extra instanceof Error ? extra.stack : JSON.stringify(extra)}\n`);
}

const logger = {
    info: (message, extra) => write(process.stdout, 'INFO', message, extra),
    warn: (message, extra) => write(process.stderr, 'WARN', message, extra),
    error: (message, extra) => write(process.stderr, 'ERROR', message, extra),
};

module.exports = { logger };
