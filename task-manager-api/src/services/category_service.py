from models.category import DEFAULT_COLOR, Category
from models.errors import NotFoundError, ValidationError


class CategoryService:
    def __init__(self, categories, tasks):
        self.categories = categories
        self.tasks = tasks

    def list_with_task_count(self):
        counts = self.tasks.count_by_category()
        return [(c, counts.get(c.id, 0)) for c in self.categories.list_all()]

    def get_category(self, category_id):
        category = self.categories.get(category_id)
        if not category:
            raise NotFoundError('Categoria não encontrada')
        return category

    def create_category(self, data):
        if not data:
            raise ValidationError('Dados inválidos')
        name = data.get('name')
        if not name:
            raise ValidationError('Nome é obrigatório')
        category = Category()
        category.name = name
        category.description = data.get('description', '')
        category.color = data.get('color', DEFAULT_COLOR)
        self.categories.add(category)
        self.categories.commit()
        return category

    def update_category(self, category_id, data):
        category = self.get_category(category_id)
        if not isinstance(data, dict):
            raise ValidationError('Dados inválidos')
        if 'name' in data:
            category.name = data['name']
        if 'description' in data:
            category.description = data['description']
        if 'color' in data:
            category.color = data['color']
        self.categories.commit()
        return category

    def delete_category(self, category_id):
        category = self.get_category(category_id)
        self.categories.delete(category)
        self.categories.commit()
