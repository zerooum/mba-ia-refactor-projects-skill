import logging
from datetime import datetime

from models.errors import ForbiddenError, NotFoundError, ValidationError
from models.task import (
    DEFAULT_PRIORITY, DEFAULT_STATUS, DONE_STATUS, MAX_TITLE_LENGTH, MIN_TITLE_LENGTH,
    VALID_STATUSES, Task,
)
from utils.helpers import calculate_percentage
from utils.helpers import utcnow

log = logging.getLogger(__name__)

DUE_DATE_FORMAT = '%Y-%m-%d'


class TaskService:
    def __init__(self, tasks, users, categories):
        self.tasks = tasks
        self.users = users
        self.categories = categories

    # ---- leitura -------------------------------------------------------
    def list_tasks(self):
        return self.tasks.list_with_relations()

    def get_task(self, task_id):
        task = self.tasks.get(task_id)
        if not task:
            raise NotFoundError('Task não encontrada')
        return task

    def search(self, query='', status='', priority='', user_id=''):
        return self.tasks.search(
            query=query or None,
            status=status or None,
            priority=self._parse_int(priority, 'Prioridade inválida') if priority else None,
            user_id=self._parse_int(user_id, 'user_id inválido') if user_id else None,
        )

    def stats(self):
        total = self.tasks.count()
        by_status = self.tasks.count_by_status()
        now = utcnow()
        overdue = sum(1 for t in self.tasks.list_all() if t.is_overdue(now))
        stats = {'total': total}
        for st in VALID_STATUSES:
            stats[st] = by_status.get(st, 0)
        stats['overdue'] = overdue
        stats['completion_rate'] = calculate_percentage(stats[DONE_STATUS], total)
        return stats

    # ---- escrita -------------------------------------------------------
    def create_task(self, data):
        if not data:
            raise ValidationError('Dados inválidos')

        title = data.get('title')
        if not title:
            raise ValidationError('Título é obrigatório')
        self._validate_title(title)

        status = data.get('status', DEFAULT_STATUS)
        priority = data.get('priority', DEFAULT_PRIORITY)
        user_id = data.get('user_id')
        category_id = data.get('category_id')
        due_date = data.get('due_date')
        tags = data.get('tags')

        if not Task.validate_status(status):
            raise ValidationError('Status inválido')
        if not Task.validate_priority(priority):
            raise ValidationError('Prioridade deve ser entre 1 e 5')
        if user_id:
            self._ensure_user(user_id)
        if category_id:
            self._ensure_category(category_id)

        task = Task()
        task.title = title
        task.description = data.get('description', '')
        task.status = status
        task.priority = priority
        task.user_id = user_id
        task.category_id = category_id
        if due_date:
            task.due_date = self._parse_due_date(due_date)
        if tags:
            task.tags = self._join_tags(tags)

        self.tasks.add(task)
        self.tasks.commit()
        log.info('Task criada: %s - %s', task.id, task.title)
        return task

    def update_task(self, task_id, data, actor):
        task = self.get_task(task_id)
        self._ensure_owner_or_admin(task, actor)
        if not data:
            raise ValidationError('Dados inválidos')

        if 'title' in data:
            self._validate_title(data['title'])
            task.title = data['title']
        if 'description' in data:
            task.description = data['description']
        if 'status' in data:
            if not Task.validate_status(data['status']):
                raise ValidationError('Status inválido')
            task.status = data['status']
        if 'priority' in data:
            if not Task.validate_priority(data['priority']):
                raise ValidationError('Prioridade deve ser entre 1 e 5')
            task.priority = data['priority']
        if 'user_id' in data:
            if data['user_id']:
                self._ensure_user(data['user_id'])
            task.user_id = data['user_id']
        if 'category_id' in data:
            if data['category_id']:
                self._ensure_category(data['category_id'])
            task.category_id = data['category_id']
        if 'due_date' in data:
            task.due_date = self._parse_due_date(data['due_date']) if data['due_date'] else None
        if 'tags' in data:
            task.tags = self._join_tags(data['tags'])

        task.updated_at = utcnow()
        self.tasks.commit()
        log.info('Task atualizada: %s', task.id)
        return task

    def delete_task(self, task_id, actor):
        task = self.get_task(task_id)
        self._ensure_owner_or_admin(task, actor)
        self.tasks.delete(task)
        self.tasks.commit()
        log.info('Task deletada: %s', task_id)

    # ---- regras auxiliares --------------------------------------------
    @staticmethod
    def _ensure_owner_or_admin(task, actor):
        if not (actor.is_admin() or task.user_id == actor.id):
            raise ForbiddenError('Acesso negado')

    @staticmethod
    def _validate_title(title):
        if not isinstance(title, str):
            raise ValidationError('Título inválido')
        if len(title) < MIN_TITLE_LENGTH:
            raise ValidationError('Título muito curto')
        if len(title) > MAX_TITLE_LENGTH:
            raise ValidationError('Título muito longo')

    def _ensure_user(self, user_id):
        if not self.users.get(user_id):
            raise NotFoundError('Usuário não encontrado')

    def _ensure_category(self, category_id):
        if not self.categories.get(category_id):
            raise NotFoundError('Categoria não encontrada')

    @staticmethod
    def _parse_due_date(value):
        try:
            return datetime.strptime(value, DUE_DATE_FORMAT)
        except (TypeError, ValueError):
            raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')

    @staticmethod
    def _join_tags(tags):
        return ','.join(tags) if isinstance(tags, list) else tags

    @staticmethod
    def _parse_int(value, message):
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValidationError(message)
