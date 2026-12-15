from infra.database import db
import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash
from utils.helpers import utcnow

VALID_ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
ADMIN_ROLE = 'admin'
MIN_PASSWORD_LENGTH = 8

# Hashes gravados pela versão anterior (MD5 hex sem salt). Aceitos só para
# login, e trocados por hash forte no primeiro login bem-sucedido.
_LEGACY_MD5_HASH = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def set_password(self, pwd):
        self.password = generate_password_hash(pwd)

    def has_legacy_password_hash(self):
        return bool(self.password) and _LEGACY_MD5_HASH.match(self.password) is not None

    def check_password(self, pwd):
        if self.has_legacy_password_hash():
            legacy = hashlib.md5(pwd.encode()).hexdigest()
            return hmac.compare_digest(legacy, self.password)
        return check_password_hash(self.password, pwd)

    def is_admin(self):
        return self.role == ADMIN_ROLE
