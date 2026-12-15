"""Optional host integrations. Bind providers before serving; the core imports no host code.

record: spawn(db, attempt_id); local_shadow: offer(task, attempt_id, config);
schedules: Schedules(db) returning an object with tick() and a stopping event.
"""
from types import SimpleNamespace

record = SimpleNamespace(spawn=lambda db, attempt_id: None)
local_shadow = SimpleNamespace(offer=lambda task, attempt_id, config: None)

class Schedules:
    def __init__(self, db):
        self.stopping = None
    def recover(self):
        pass
    def tick(self):
        pass

schedules = SimpleNamespace(Schedules=Schedules)
