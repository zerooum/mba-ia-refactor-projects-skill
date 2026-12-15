from sqlalchemy import func, select

from models.user import User


class UserRepository:
    def __init__(self, db):
        self.db = db

    @property
    def session(self):
        return self.db.session

    def get(self, user_id):
        return self.session.get(User, user_id)

    def get_by_email(self, email):
        return self.session.execute(select(User).where(User.email == email)).scalars().first()

    def list_all(self):
        return self.session.execute(select(User).order_by(User.id)).scalars().all()

    def count(self):
        return self.session.scalar(select(func.count(User.id)))

    def add(self, user):
        self.session.add(user)

    def delete(self, user):
        self.session.delete(user)

    def commit(self):
        self.session.commit()
