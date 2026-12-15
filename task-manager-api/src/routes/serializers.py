"""View: o que cada recurso expõe no JSON. Campo fora da allowlist não sai."""

from utils.helpers import format_date
from utils.helpers import utcnow


def task_to_dict(t):
    return {
        'id': t.id,
        'title': t.title,
        'description': t.description,
        'status': t.status,
        'priority': t.priority,
        'user_id': t.user_id,
        'category_id': t.category_id,
        'created_at': str(t.created_at),
        'updated_at': str(t.updated_at),
        'due_date': format_date(t.due_date),
        'tags': t.tags.split(',') if t.tags else [],
    }


def task_with_overdue(t, now=None):
    data = task_to_dict(t)
    data['overdue'] = t.is_overdue(now or utcnow())
    return data


def task_list_item(t, now=None):
    data = task_with_overdue(t, now)
    data['user_name'] = t.user.name if t.user else None
    data['category_name'] = t.category.name if t.category else None
    return data


def user_task_item(t, now=None):
    return {
        'id': t.id,
        'title': t.title,
        'description': t.description,
        'status': t.status,
        'priority': t.priority,
        'created_at': str(t.created_at),
        'due_date': format_date(t.due_date),
        'overdue': t.is_overdue(now or utcnow()),
    }


def user_to_dict(u):
    return {
        'id': u.id,
        'name': u.name,
        'email': u.email,
        'role': u.role,
        'active': u.active,
        'created_at': str(u.created_at),
    }


def user_list_item(u, task_count):
    return {
        'id': u.id,
        'name': u.name,
        'email': u.email,
        'role': u.role,
        'active': u.active,
        'created_at': str(u.created_at),
        'task_count': task_count,
    }


def category_to_dict(c):
    return {
        'id': c.id,
        'name': c.name,
        'description': c.description,
        'color': c.color,
        'created_at': str(c.created_at),
    }


def category_with_count(c, task_count):
    data = category_to_dict(c)
    data['task_count'] = task_count
    return data
