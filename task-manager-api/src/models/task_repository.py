from sqlalchemy import case, delete, func, or_, select
from sqlalchemy.orm import joinedload

from models.task import Task


class TaskRepository:
    """Acesso a dados de Task. Recebe a extensão SQLAlchemy por injeção."""

    def __init__(self, db):
        self.db = db

    @property
    def session(self):
        return self.db.session

    def get(self, task_id):
        return self.session.get(Task, task_id)

    def list_all(self):
        return self.session.execute(select(Task).order_by(Task.id)).scalars().all()

    def list_with_relations(self):
        stmt = (
            select(Task)
            .options(joinedload(Task.user), joinedload(Task.category))
            .order_by(Task.id)
        )
        return self.session.execute(stmt).unique().scalars().all()

    def list_by_user(self, user_id):
        stmt = select(Task).where(Task.user_id == user_id).order_by(Task.id)
        return self.session.execute(stmt).scalars().all()

    def search(self, query=None, status=None, priority=None, user_id=None):
        stmt = select(Task)
        if query:
            stmt = stmt.where(or_(Task.title.like(f'%{query}%'), Task.description.like(f'%{query}%')))
        if status:
            stmt = stmt.where(Task.status == status)
        if priority is not None:
            stmt = stmt.where(Task.priority == priority)
        if user_id is not None:
            stmt = stmt.where(Task.user_id == user_id)
        return self.session.execute(stmt.order_by(Task.id)).scalars().all()

    def count(self):
        return self.session.scalar(select(func.count(Task.id)))

    def count_by_status(self):
        rows = self.session.execute(select(Task.status, func.count(Task.id)).group_by(Task.status))
        return {status: n for status, n in rows}

    def count_by_priority(self):
        rows = self.session.execute(select(Task.priority, func.count(Task.id)).group_by(Task.priority))
        return {priority: n for priority, n in rows}

    def count_by_user(self):
        rows = self.session.execute(select(Task.user_id, func.count(Task.id)).group_by(Task.user_id))
        return {user_id: n for user_id, n in rows}

    def count_by_category(self):
        rows = self.session.execute(select(Task.category_id, func.count(Task.id)).group_by(Task.category_id))
        return {category_id: n for category_id, n in rows}

    def completion_by_user(self, done_status):
        """{user_id: (total, concluídas)} em uma query."""
        done = func.sum(case((Task.status == done_status, 1), else_=0))
        rows = self.session.execute(
            select(Task.user_id, func.count(Task.id), done).group_by(Task.user_id)
        )
        return {user_id: (total, int(completed or 0)) for user_id, total, completed in rows}

    def count_created_since(self, since):
        return self.session.scalar(select(func.count(Task.id)).where(Task.created_at >= since))

    def count_with_status_updated_since(self, status, since):
        stmt = select(func.count(Task.id)).where(Task.status == status, Task.updated_at >= since)
        return self.session.scalar(stmt)

    def add(self, task):
        self.session.add(task)

    def delete(self, task):
        self.session.delete(task)

    def delete_by_user(self, user_id):
        self.session.execute(delete(Task).where(Task.user_id == user_id))

    def commit(self):
        self.session.commit()
