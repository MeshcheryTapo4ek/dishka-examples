from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol, Any
from dishka import Provider, Scope, provide, alias, make_container

class DbSession:
    """Emulates an ORM connection."""
    
    def __init__(self) -> None:
        print("    [DB] 🔓 Connection OPENED")

    def execute(self, query: str) -> None:
        print(f"      -> Executing SQL: {query}")

    def commit(self) -> None:
        print("    [DB] ✅ Transaction COMMITTED\n")

    def rollback(self) -> None:
        print("    [DB] ❌ Transaction ROLLED BACK\n")

    def close(self) -> None:
        print("    [DB] 🔒 Connection CLOSED")

class I_TaskRepository(Protocol):
    """Domain repository interface."""
    def save_task(self, title: str) -> None: ...

class UnitOfWork(Protocol):
    """Transaction boundary contract."""
    def __enter__(self) -> "UnitOfWork": ...
    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None: ...

@dataclass
class PostgresTaskRepository(I_TaskRepository):
    """Physical implementation of the task repository."""
    session: DbSession 

    def save_task(self, title: str) -> None:
        self.session.execute(f"INSERT INTO tasks (title) VALUES ('{title}')")

@dataclass
class DbUnitOfWork(UnitOfWork):
    """Physical implementation of transaction management."""
    session: DbSession

    def __enter__(self) -> "DbUnitOfWork":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if exc_type is not None:
            self.session.rollback()
        else:
            self.session.commit()

@dataclass
class TaskService:
    """Business logic for tasks."""
    repo: I_TaskRepository
    uow: UnitOfWork

    def create_task(self, title: str) -> None:
        print(f"  [Service] Processing task creation: {title}")
        
        # Транзакция управляется здесь, на уровне бизнес-логики
        with self.uow:
            if title == "Error":
                raise ValueError("Unexpected business error occurred!")
            self.repo.save_task(title)

class TrackerProvider(Provider):
    scope = Scope.REQUEST

    @provide()
    def get_db_session(self) -> Iterable[DbSession]:
        """Manages ONLY the resource (connection) lifecycle."""
        session = DbSession()
        # Выдаем ресурс
        yield session
        # Гарантированно закрываем при уничтожении скоупа
        session.close()

    repo = provide(PostgresTaskRepository)
    repo_alias = alias(source=PostgresTaskRepository, provides=I_TaskRepository)
    
    uow = provide(DbUnitOfWork, provides=UnitOfWork)
    service = provide(TaskService)


def main() -> None:
    container = make_container(TrackerProvider())

    print("=== SCENARIO 1: Successful task creation ===")
    with container() as request_container:
        service = request_container.get(TaskService)
        service.create_task("Write documentation")

    print("=== SCENARIO 2: Business logic error ===")
    try:
        with container() as request_container:
            service = request_container.get(TaskService)
            service.create_task("Error")
    except ValueError:
        print("  [Main] Error gracefully handled at the top level.\n")

    container.close()

if __name__ == "__main__":
    main()