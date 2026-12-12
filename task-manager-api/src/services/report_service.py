from datetime import timedelta

from models.constants import HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, TASK_STATUSES
from models.errors import NotFoundError
from models.clock import utc_now


def _rate(part, total):
    return round((part / total) * 100, 2) if total > 0 else 0


class ReportService:
    def __init__(self, tasks, users, categories):
        self.tasks = tasks
        self.users = users
        self.categories = categories

    def summary(self, now=None):
        now = now or utc_now()
        by_status = self.tasks.count_by_status()
        by_priority = self.tasks.count_by_priority()

        overdue = [
            {'id': t.id, 'title': t.title, 'due_date': str(t.due_date), 'days_overdue': (now - t.due_date).days}
            for t in self.tasks.list_all() if t.is_overdue(now)
        ]
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        productivity = [
            {'user_id': uid, 'user_name': name, 'total_tasks': total, 'completed_tasks': done,
             'completion_rate': _rate(done, total)}
            for uid, name, total, done in self.tasks.completion_by_user()
        ]
        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': sum(by_status.values()),
                'total_users': self.users.count(),
                'total_categories': self.categories.count(),
            },
            'tasks_by_status': {s: by_status.get(s, 0) for s in TASK_STATUSES},
            'tasks_by_priority': {label: by_priority.get(p, 0) for p, label in PRIORITY_LABELS.items()},
            'overdue': {'count': len(overdue), 'tasks': overdue},
            'recent_activity': {
                'tasks_created_last_7_days': self.tasks.count_created_since(since),
                'tasks_completed_last_7_days': self.tasks.count_done_since(since),
            },
            'user_productivity': productivity,
        }

    def user_report(self, user_id, now=None):
        now = now or utc_now()
        user = self.users.get(user_id)
        if not user:
            raise NotFoundError('Usuário não encontrado')
        tasks = self.tasks.list_by_user(user_id)
        counts = {s: sum(1 for t in tasks if t.status == s) for s in TASK_STATUSES}
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': len(tasks),
                **counts,
                'overdue': sum(1 for t in tasks if t.is_overdue(now)),
                'high_priority': sum(1 for t in tasks if t.priority <= HIGH_PRIORITY_MAX),
                'completion_rate': _rate(counts['done'], len(tasks)),
            },
        }
