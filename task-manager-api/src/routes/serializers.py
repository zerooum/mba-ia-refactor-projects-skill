"""View: o que cada recurso expõe no JSON. Mantém exatamente as chaves do contrato original."""


def task_detail(task, now=None):
    data = task.to_dict()
    data['overdue'] = task.is_overdue(now)
    return data


def task_list_item(task, now=None):
    data = task_detail(task, now)
    data['user_name'] = task.user.name if task.user_id and task.user else None
    data['category_name'] = task.category.name if task.category_id and task.category else None
    return data


def user_task_item(task, now=None):
    return {
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'created_at': str(task.created_at),
        'due_date': str(task.due_date) if task.due_date else None,
        'overdue': task.is_overdue(now),
    }


def user_public(user):
    return user.to_dict()


def user_list_item(user, task_count):
    return {
        'id': user.id,
        'name': user.name,
        'email': user.email,
        'role': user.role,
        'active': user.active,
        'created_at': str(user.created_at),
        'task_count': task_count,
    }


def user_detail(user, tasks):
    data = user_public(user)
    data['tasks'] = [t.to_dict() for t in tasks]
    return data


def category_with_count(category, task_count):
    data = category.to_dict()
    data['task_count'] = task_count
    return data
