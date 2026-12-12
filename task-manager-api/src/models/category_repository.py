from sqlalchemy import func, select

from models.category import Category


class CategoryRepository:
    def __init__(self, db):
        self.db = db

    def get(self, category_id):
        return self.db.session.get(Category, category_id)

    def list_all(self):
        return self.db.session.execute(select(Category)).scalars().all()

    def count(self):
        return self.db.session.execute(select(func.count(Category.id))).scalar_one()

    def add(self, category):
        self.db.session.add(category)
        self.db.session.commit()
        return category

    def save(self):
        self.db.session.commit()

    def delete(self, category):
        self.db.session.delete(category)
        self.db.session.commit()

    def rollback(self):
        self.db.session.rollback()
