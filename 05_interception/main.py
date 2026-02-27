from dataclasses import dataclass
from typing import Protocol
from dishka import Provider, Scope, provide, decorate, make_container

class TaskRepository(Protocol):
    """Domain repository interface."""
    def save_task(self, title: str) -> None: ...

@dataclass
class PostgresTaskRepository(TaskRepository):
    """Physical database implementation."""
    
    def save_task(self, title: str) -> None:
        print(f"      [Postgres] Executing INSERT: '{title}'")

@dataclass
class TaskService:
    """Business logic layer."""
    repo: TaskRepository

    def create_task(self, title: str) -> None:
        print(f"  [Service] Creating task: '{title}'")
        self.repo.save_task(title)

@dataclass
class LoggingTaskRepository(TaskRepository):
    """
    Decorator pattern.
    Wraps the original repository to inject logging seamlessly.
    """
    inner_repo: TaskRepository

    def save_task(self, title: str) -> None:
        print(f"    [Logger] 🕒 Start saving task: '{title}'...")
        self.inner_repo.save_task(title)
        print(f"    [Logger] ✅ Task '{title}' saved successfully.")

class TrackerProvider(Provider):
    scope = Scope.REQUEST

    # Base components
    repo = provide(source=PostgresTaskRepository, provides=TaskRepository)
    service = provide(TaskService)

    # Graph interception
    @decorate
    def add_logging(self, original_repo: TaskRepository) -> TaskRepository:
        """
        Intercepts TaskRepository resolution in the DI graph.
        Wraps the instance in LoggingTaskRepository before injecting it.
        """
        return LoggingTaskRepository(original_repo)
    
def main() -> None:
    container = make_container(TrackerProvider())

    print("=== BUSINESS LOGIC EXECUTION ===")
    with container() as request_container:
        service = request_container.get(TaskService)
        service.create_task("Configure monitoring")

    container.close()

if __name__ == "__main__":
    main()