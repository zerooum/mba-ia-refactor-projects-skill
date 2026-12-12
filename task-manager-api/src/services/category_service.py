from models.category import Category
from models.constants import DEFAULT_COLOR
from models.errors import NotFoundError, ValidationError


def _require_body(data):
    if not isinstance(data, dict) or not data:
        raise ValidationError('Dados inválidos')


def _check_color(data):
    if 'color' in data and not Category.is_valid_color(data['color']):
        raise ValidationError('Cor inválida')


class CategoryService:
    def __init__(self, categories, tasks):
        self.categories = categories
        self.tasks = tasks

    def list_with_counts(self):
        counts = self.tasks.count_by_category()
        return [(c, counts.get(c.id, 0)) for c in self.categories.list_all()]

    def get_category(self, category_id):
        category = self.categories.get(category_id)
        if not category:
            raise NotFoundError('Categoria não encontrada')
        return category

    def create_category(self, data):
        _require_body(data)
        if not data.get('name') or not isinstance(data['name'], str):
            raise ValidationError('Nome é obrigatório')
        _check_color(data)
        category = Category()
        category.name = data['name']
        category.description = data.get('description', '')
        category.color = data.get('color', DEFAULT_COLOR)
        return self.categories.add(category)

    def update_category(self, category_id, data):
        category = self.get_category(category_id)
        _require_body(data)
        if 'name' in data and (not data['name'] or not isinstance(data['name'], str)):
            raise ValidationError('Nome é obrigatório')
        _check_color(data)
        if 'name' in data:
            category.name = data['name']
        if 'description' in data:
            category.description = data['description']
        if 'color' in data:
            category.color = data['color']
        self.categories.save()
        return category

    def delete_category(self, category_id):
        self.categories.delete(self.get_category(category_id))
