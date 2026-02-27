from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Protocol, Any
from litestar import Litestar, post
from dishka import Provider, Scope, provide, make_async_container
from dishka.integrations.litestar import FromDishka, inject, setup_dishka
import uvicorn

class DbSession:
    """Emulates an asynchronous database connection."""
    
    async def execute(self, query: str) -> None:
        print(f"      [DB] Executing SQL: {query}")
        
    async def commit(self) -> None:
        print("      [DB] ✅ COMMIT (Data saved)")

    async def rollback(self) -> None:
        print("      [DB] ❌ ROLLBACK (Transaction aborted)")
        
    async def close(self) -> None:
        print("      [DB] 🔒 Connection closed")

class TaskRepository(Protocol):
    """Domain repository interface."""
    async def save_task(self, title: str) -> None: ...

class NotificationService(Protocol):
    """Domain notification interface."""
    async def notify(self, message: str) -> None: ...

class UnitOfWork(Protocol):
    """Transaction boundary contract."""
    async def __aenter__(self) -> "UnitOfWork": ...
    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None: ...

@dataclass
class PostgresTaskRepository(TaskRepository):
    """Physical database implementation."""
    session: DbSession
        
    async def save_task(self, title: str) -> None:
        await self.session.execute(f"INSERT INTO tasks (title) VALUES ('{title}')")

class EmailNotificationService(NotificationService):
    """Physical email notification implementation."""
    async def notify(self, message: str) -> None:
        if "error" in message.lower():
            print("  [EmailNotificationService] 🚨 Forbidden substring found!")
            raise ValueError("The substring 'error' is forbidden!")
        
        print(f"      [Email] Sending email: {message} 📧")

@dataclass
class DbUnitOfWork(UnitOfWork):
    """Asynchronous Unit of Work implementation."""
    session: DbSession

    async def __aenter__(self) -> "DbUnitOfWork":
        print("    [UoW] 🏁 Transaction started")
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if exc_type is not None:
            print(f"    [UoW] ⚠️ Caught error ({exc_type.__name__}). Initiating rollback.")
            await self.session.rollback()
        else:
            print("    [UoW] 🆗 No errors. Initiating commit.")
            await self.session.commit()

@dataclass
class TaskService:
    """Business logic for tasks."""
    repo: TaskRepository
    uow: UnitOfWork
    notifier: NotificationService
        
    async def create_task(self, title: str) -> dict[str, str]:
        print(f"  [Service] Processing creation request: '{title}'")
        
        async with self.uow:
            
            await self.repo.save_task(title)
            await self.notifier.notify(f"New task: {title}")
            
        return {"status": "success", "task": title}

class ApiProvider(Provider):
    scope = Scope.REQUEST

    @provide()
    async def get_session(self) -> AsyncGenerator[DbSession, None]:
        """Manages only the physical database connection lifecycle."""
        print("\n[DI] Opening physical DB connection 🔓")
        session = DbSession()
        yield session
        await session.close()

    repo = provide(PostgresTaskRepository, provides=TaskRepository)
    notifier = provide(EmailNotificationService, provides=NotificationService)
    uow = provide(DbUnitOfWork, provides=UnitOfWork)
    service = provide(TaskService)


@post("/tasks")
@inject
async def create_task_handler(data: dict[str, str], service: FromDishka[TaskService]) -> dict[str, str]:
    """Litestar HTTP endpoint."""
    print("\n---> [HTTP] Received POST /tasks")
    return await service.create_task(data["title"])

def create_app() -> Litestar:
    """Application factory for ASGI server."""
    container = make_async_container(ApiProvider())
    app = Litestar(route_handlers=[create_task_handler])
    setup_dishka(container, app)
    return app

if __name__ == "__main__":
    print("🚀 API running on http://127.0.0.1:8000")
    print("💡 Run in terminal:")
    print("""1. Success: curl -X POST -H "Content-Type: application/json" -d '{"title": "Learn Dishka"}' http://127.0.0.1:8000/tasks""")
    print("""2. Error: curl -X POST -H "Content-Type: application/json" -d '{"title": "error"}' http://127.0.0.1:8000/tasks""")
    
    app = create_app()
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")