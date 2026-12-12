/** Cache em memória com limite de tamanho e TTL (substitui o globalCache sem limite). */
class Cache {
    constructor({ maxSize = 500, ttlMs = 60 * 60 * 1000 } = {}) {
        this.maxSize = maxSize;
        this.ttlMs = ttlMs;
        this.store = new Map();
    }

    get(key) {
        const entry = this.store.get(key);
        if (!entry) return undefined;
        if (entry.expiresAt <= Date.now()) {
            this.store.delete(key);
            return undefined;
        }
        return entry.value;
    }

    set(key, value) {
        this.store.delete(key);
        if (this.store.size >= this.maxSize) {
            this.store.delete(this.store.keys().next().value);
        }
        this.store.set(key, { value, expiresAt: Date.now() + this.ttlMs });
    }
}

module.exports = { Cache };
