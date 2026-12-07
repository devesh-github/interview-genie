"""Single-event-loop API gate: deletion waits for in-flight API work.
Production must run exactly one worker. Not a distributed lock.
"""
import asyncio
from contextlib import asynccontextmanager


class AccountGate:
    def __init__(self):
        self.condition = asyncio.Condition()
        self.readers = 0
        self.writers = 0
        self.active = False

    @asynccontextmanager
    async def hold(self, exclusive=False):
        async with self.condition:
            if exclusive:
                self.writers += 1
                try:
                    await self.condition.wait_for(lambda: not self.active and not self.readers)
                    self.active = True
                finally:
                    self.writers -= 1
                    self.condition.notify_all()
            else:
                await self.condition.wait_for(lambda: not self.active and not self.writers)
                self.readers += 1
        try:
            yield
        finally:
            async with self.condition:
                if exclusive:
                    self.active = False
                else:
                    self.readers -= 1
                self.condition.notify_all()


class AccountGateMiddleware:
    def __init__(self, app):
        self.app = app
        self.gate = AccountGate()

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or not scope['path'].startswith('/api/'):
            return await self.app(scope, receive, send)
        exclusive = scope['path'].rstrip('/') == '/api/auth/account' and scope['method'] == 'DELETE'
        async with self.gate.hold(exclusive):
            await self.app(scope, receive, send)
