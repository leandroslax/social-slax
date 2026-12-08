"""Route task messages to the active workspace broker; workers keep static scope."""

from celery import Celery
from .context import current_workspace


class WorkspaceDispatcher:
    def __init__(self, original):
        self.original = original
        self.senders = {}

    def __getattr__(self, key):
        return getattr(self.original, key)

    def send_task(self, name, *args, **kwargs):
        c = current_workspace.get()
        if not c or c.config.redis_url == self.original.conf.broker_url:
            return self.original.send_task(name, *args, **kwargs)
        if c.id not in self.senders:
            sender = Celery(
                "slax_" + c.id, broker=c.config.redis_url, backend=c.config.redis_url
            )
            sender.conf.update(
                task_default_queue="slax-social",
                task_serializer="json",
                result_serializer="json",
                accept_content=["json"],
                broker_connection_timeout=3,
                broker_transport_options={
                    "socket_timeout": 3,
                    "socket_connect_timeout": 3,
                },
            )
            self.senders[c.id] = sender
        return self.senders[c.id].send_task(name, *args, **kwargs)
