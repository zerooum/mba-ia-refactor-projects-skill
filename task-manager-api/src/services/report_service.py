from datetime import timedelta

from models.errors import NotFoundError
from models.task import DONE_STATUS, VALID_STATUSES
from utils.helpers import calculate_percentage
from utils.helpers import utcnow

RECENT_ACTIVITY_DAYS = 7
HIGH_PRIORITY_MAX = 2
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}


class ReportService:
    def __init__(self, tasks, users, categories):
        self.tasks = tasks
        self.users = users
        self.categories = categories

    def summary(self):
        now = utcnow()
        by_status = self.tasks.count_by_status()
        by_priority = self.tasks.count_by_priority()

        overdue_list = [
            {
                'id': t.id,
                'title': t.title,
                'due_date': str(t.due_date),
                'days_overdue': (now - t.due_date).days,
            }
            for t in self.tasks.list_all()
            if t.is_overdue(now)
        ]

        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        completion = self.tasks.completion_by_user(DONE_STATUS)
        user_stats = []
        for u in self.users.list_all():
            total, completed = completion.get(u.id, (0, 0))
            user_stats.append({
                'user_id': u.id,
                'user_name': u.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': calculate_percentage(completed, total),
            })

        return {
            'generated_at': str(utcnow()),
            'overview': {
                'total_tasks': self.tasks.count(),
                'total_users': self.users.count(),
                'total_categories': self.categories.count(),
            },
            'tasks_by_status': {st: by_status.get(st, 0) for st in VALID_STATUSES},
            'tasks_by_priority': {label: by_priority.get(p, 0) for p, label in PRIORITY_LABELS.items()},
            'overdue': {'count': len(overdue_list), 'tasks': overdue_list},
            'recent_activity': {
                'tasks_created_last_7_days': self.tasks.count_created_since(since),
                'tasks_completed_last_7_days': self.tasks.count_with_status_updated_since(DONE_STATUS, since),
            },
            'user_productivity': user_stats,
        }

    def user_report(self, user_id):
        user = self.users.get(user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')

        tasks = self.tasks.list_by_user(user_id)
        now = utcnow()
        by_status = {st: 0 for st in VALID_STATUSES}
        overdue = 0
        high_priority = 0
        for t in tasks:
            if t.status in by_status:
                by_status[t.status] += 1
            if t.priority <= HIGH_PRIORITY_MAX:
                high_priority += 1
            if t.is_overdue(now):
                overdue += 1

        total = len(tasks)
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': total,
                'done': by_status['done'],
                'pending': by_status['pending'],
                'in_progress': by_status['in_progress'],
                'cancelled': by_status['cancelled'],
                'overdue': overdue,
                'high_priority': high_priority,
                'completion_rate': calculate_percentage(by_status[DONE_STATUS], total),
            },
        }
