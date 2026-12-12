from datetime import datetime

from models.constants import ADMIN_ROLE, DATE_FORMAT, DEFAULT_PRIORITY, MAX_TITLE_LENGTH, MIN_TITLE_LENGTH
from models.errors import ForbiddenError, NotFoundError, ValidationError
from models.task import Task
from models.clock import utc_now


def _require_body(data):
    if not isinstance(data, dict) or not data:
        raise ValidationError('Dados inválidos')


class TaskService:
    def __init__(self, tasks, users, categories):
        self.tasks = tasks
        self.users = users
        self.categories = categories

    # --- leitura -------------------------------------------------------------
    def list_tasks(self, page=None):
        return self.tasks.list_with_relations(page)

    def get_task(self, task_id):
        task = self.tasks.get(task_id)
        if not task:
            raise NotFoundError('Task não encontrada')
        return task

    def search(self, text=None, status=None, priority=None, user_id=None):
        return self.tasks.search(text=text, status=status, priority=priority, user_id=user_id)

    def stats(self, now=None):
        by_status = self.tasks.count_by_status()
        total = sum(by_status.values())
        done = by_status.get('done', 0)
        overdue = sum(1 for t in self.tasks.list_all() if t.is_overdue(now))
        return {
            'total': total,
            'pending': by_status.get('pending', 0),
            'in_progress': by_status.get('in_progress', 0),
            'done': done,
            'cancelled': by_status.get('cancelled', 0),
            'overdue': overdue,
            'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
        }

    # --- escrita -------------------------------------------------------------
    def create_task(self, data):
        _require_body(data)
        if not data.get('title'):
            raise ValidationError('Título é obrigatório')
        fields = self._validate(data)

        task = Task()
        task.title = fields['title']
        task.description = data.get('description', '')
        task.status = fields.get('status', 'pending')
        task.priority = fields.get('priority', DEFAULT_PRIORITY)
        task.user_id = data.get('user_id')
        task.category_id = data.get('category_id')
        if fields.get('due_date'):
            task.due_date = fields['due_date']
        if data.get('tags'):
            task.tags = fields['tags']
        return self.tasks.add(task)

    def update_task(self, task_id, data, actor):
        task = self.get_task(task_id)
        self._ensure_owner_or_admin(task, actor)
        _require_body(data)
        fields = self._validate(data)
        for key, value in fields.items():
            setattr(task, key, value)
        if 'description' in data:
            task.description = data['description']
        task.updated_at = utc_now()
        self.tasks.save()
        return task

    def delete_task(self, task_id, actor):
        task = self.get_task(task_id)
        self._ensure_owner_or_admin(task, actor)
        self.tasks.delete(task)

    @staticmethod
    def _ensure_owner_or_admin(task, actor):
        """Escrita (update e delete) na task: só o responsável (`task.user_id`) ou admin."""
        if actor.get('role') != ADMIN_ROLE and task.user_id != actor.get('id'):
            raise ForbiddenError('Acesso negado')

    # --- regra única de validação para create e update ----------------------
    def _validate(self, data):
        fields = {}
        if 'title' in data:
            title = data['title']
            if not isinstance(title, str):
                raise ValidationError('Título é obrigatório')
            if len(title) < MIN_TITLE_LENGTH:
                raise ValidationError('Título muito curto')
            if len(title) > MAX_TITLE_LENGTH:
                raise ValidationError('Título muito longo')
            fields['title'] = title
        if 'status' in data:
            if not Task.validate_status(data['status']):
                raise ValidationError('Status inválido')
            fields['status'] = data['status']
        if 'priority' in data:
            if isinstance(data['priority'], bool) or not isinstance(data['priority'], int):
                raise ValidationError('Prioridade inválida')
            if not Task.validate_priority(data['priority']):
                raise ValidationError('Prioridade deve ser entre 1 e 5')
            fields['priority'] = data['priority']
        if 'user_id' in data:
            if data['user_id'] and not self.users.get(data['user_id']):
                raise NotFoundError('Usuário não encontrado')
            fields['user_id'] = data['user_id']
        if 'category_id' in data:
            if data['category_id'] and not self.categories.get(data['category_id']):
                raise NotFoundError('Categoria não encontrada')
            fields['category_id'] = data['category_id']
        if 'due_date' in data:
            fields['due_date'] = self._parse_date(data['due_date']) if data['due_date'] else None
        if 'tags' in data:
            tags = data['tags']
            fields['tags'] = ','.join(tags) if isinstance(tags, list) else tags
        return fields

    @staticmethod
    def _parse_date(value):
        try:
            return datetime.strptime(value, DATE_FORMAT)
        except (TypeError, ValueError):
            raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')
