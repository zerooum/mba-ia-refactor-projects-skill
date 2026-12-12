from sqlalchemy import func, select

from models.task import Task
from models.user import User


class UserRepository:
    def __init__(self, db):
        self.db = db

    def get(self, user_id):
        return self.db.session.get(User, user_id)

    def get_by_email(self, email):
        return self.db.session.execute(select(User).filter_by(email=email)).scalars().first()

    def count(self):
        return self.db.session.execute(select(func.count(User.id))).scalar_one()

    def list_with_task_counts(self, page=None):
        stmt = (select(User, func.count(Task.id))
                .outerjoin(Task, Task.user_id == User.id)
                .group_by(User.id).order_by(User.id))
        if page:
            limit, offset = page
            stmt = stmt.limit(limit).offset(offset)
        return self.db.session.execute(stmt).all()

    def add(self, user):
        self.db.session.add(user)
        self.db.session.commit()
        return user

    def save(self):
        self.db.session.commit()

    def delete(self, user):
        self.db.session.delete(user)
        self.db.session.commit()

    def rollback(self):
        self.db.session.rollback()
