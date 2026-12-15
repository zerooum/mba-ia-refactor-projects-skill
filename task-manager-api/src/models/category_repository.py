from sqlalchemy import func, select

from models.category import Category


class CategoryRepository:
    def __init__(self, db):
        self.db = db

    @property
    def session(self):
        return self.db.session

    def get(self, category_id):
        return self.session.get(Category, category_id)

    def list_all(self):
        return self.session.execute(select(Category).order_by(Category.id)).scalars().all()

    def count(self):
        return self.session.scalar(select(func.count(Category.id)))

    def add(self, category):
        self.session.add(category)

    def delete(self, category):
        self.session.delete(category)

    def commit(self):
        self.session.commit()
