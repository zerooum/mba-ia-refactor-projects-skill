import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from infra.database import db
from models.constants import ADMIN_ROLE
from models.clock import utc_now

_LEGACY_MD5 = re.compile(r'^[0-9a-f]{32}$')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default='user')
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self):
        """Campos públicos. O hash da senha nunca sai daqui."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at)
        }

    def set_password(self, pwd):
        self.password = generate_password_hash(pwd)

    def has_legacy_hash(self):
        return bool(self.password) and bool(_LEGACY_MD5.match(self.password))

    def check_password(self, pwd):
        if self.has_legacy_hash():
            # Hash MD5 gravado antes da refatoração: verificado só para migrar (ver UserService.authenticate).
            legacy = hashlib.md5(pwd.encode()).hexdigest()  # noqa: S324 - leitura de legado, nunca gravação
            return hmac.compare_digest(self.password, legacy)
        return check_password_hash(self.password, pwd)

    def is_admin(self):
        return self.role == ADMIN_ROLE
