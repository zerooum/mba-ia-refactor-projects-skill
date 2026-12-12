from sqlalchemy import case, delete, func, or_, select
from sqlalchemy.orm import joinedload

from models.task import Task


class TaskRepository:
    def __init__(self, db):
        self.db = db

    def get(self, task_id):
        return self.db.session.get(Task, task_id)

    def list_all(self):
        return self.db.session.execute(select(Task)).scalars().all()

    def list_with_relations(self, page=None):
        stmt = select(Task).options(joinedload(Task.user), joinedload(Task.category)).order_by(Task.id)
        if page:
            limit, offset = page
            stmt = stmt.limit(limit).offset(offset)
        return self.db.session.execute(stmt).scalars().all()

    def list_by_user(self, user_id):
        return self.db.session.execute(select(Task).filter_by(user_id=user_id)).scalars().all()

    def search(self, text=None, status=None, priority=None, user_id=None):
        stmt = select(Task)
        if text:
            pattern = '%' + text.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
            stmt = stmt.where(or_(Task.title.like(pattern, escape='\\'),
                                  Task.description.like(pattern, escape='\\')))
        if status:
            stmt = stmt.where(Task.status == status)
        if priority is not None:
            stmt = stmt.where(Task.priority == priority)
        if user_id is not None:
            stmt = stmt.where(Task.user_id == user_id)
        return self.db.session.execute(stmt).scalars().all()

    def count(self):
        return self.db.session.execute(select(func.count(Task.id))).scalar_one()

    def count_by_status(self):
        rows = self.db.session.execute(select(Task.status, func.count(Task.id)).group_by(Task.status))
        return {status: total for status, total in rows}

    def count_by_priority(self):
        rows = self.db.session.execute(select(Task.priority, func.count(Task.id)).group_by(Task.priority))
        return {priority: total for priority, total in rows}

    def count_by_category(self):
        rows = self.db.session.execute(
            select(Task.category_id, func.count(Task.id)).group_by(Task.category_id))
        return {category_id: total for category_id, total in rows}

    def count_created_since(self, since):
        return self.db.session.execute(
            select(func.count(Task.id)).where(Task.created_at >= since)).scalar_one()

    def count_done_since(self, since):
        return self.db.session.execute(
            select(func.count(Task.id)).where(Task.status == 'done', Task.updated_at >= since)).scalar_one()

    def completion_by_user(self):
        """(user_id, total, done) por usuário, numa query só."""
        from models.user import User
        done = func.sum(case((Task.status == 'done', 1), else_=0))
        stmt = (select(User.id, User.name, func.count(Task.id), func.coalesce(done, 0))
                .outerjoin(Task, Task.user_id == User.id)
                .group_by(User.id).order_by(User.id))
        return self.db.session.execute(stmt).all()

    def delete_by_user(self, user_id):
        self.db.session.execute(delete(Task).where(Task.user_id == user_id))

    def add(self, task):
        self.db.session.add(task)
        self.db.session.commit()
        return task

    def save(self):
        self.db.session.commit()

    def delete(self, task):
        self.db.session.delete(task)
        self.db.session.commit()

    def rollback(self):
        self.db.session.rollback()
