from pathlib import Path
from celery.beat import PersistentScheduler


class ProbedScheduler(PersistentScheduler):
    def tick(self, *args, **kwargs):
        Path("/tmp/scheduler-heartbeat").touch()
        return super().tick(*args, **kwargs)
