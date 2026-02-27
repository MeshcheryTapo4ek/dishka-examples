from dataclasses import dataclass
from typing import Protocol
from dishka import Provider, Scope, provide, AnyOf, make_container

class I_TaskWriter(Protocol):
    """Write-only contract (Commands)."""
    def save_task(self, title: str) -> None: ...

class I_TaskReader(Protocol):
    """Read-only contract (Queries)."""
    def get_task(self, task_id: int) -> str: ...

@dataclass
class PostgresTaskRepository:
    """Physical database class. Implements both Reader and Writer."""
    
    def __post_init__(self) -> None:
        print("  [REQUEST] Single PostgresTaskRepository instance created")

    def save_task(self, title: str) -> None:
        print(f"    -> [Postgres] Inserting into DB: '{title}'")

    def get_task(self, task_id: int) -> str:
        return f"Task #{task_id} from DB"

@dataclass
class TaskCreatorService:
    """Depends only on the writer interface."""
    writer: I_TaskWriter

    def __post_init__(self) -> None:
        print("  [REQUEST] TaskCreatorService created")

    def add(self, title: str) -> None:
        self.writer.save_task(title)

@dataclass
class TaskViewerService:
    """Depends only on the reader interface."""
    reader: I_TaskReader

    def __post_init__(self) -> None:
        print("  [REQUEST] TaskViewerService created")

    def view(self, task_id: int) -> None:
        print(f"    -> [Business Logic] Retrieved: {self.reader.get_task(task_id)}")

class TrackerProvider(Provider):
    scope=Scope.REQUEST

    repo = provide(
        source=PostgresTaskRepository,
        provides=AnyOf[I_TaskWriter, I_TaskReader],
    )

    creator = provide(TaskCreatorService)
    viewer = provide(TaskViewerService)

def main() -> None:
    container = make_container(TrackerProvider())

    print("=== COMPLEX HTTP REQUEST PROCESSING ===")
    with container() as request_container:
        creator_svc = request_container.get(TaskCreatorService)
        viewer_svc = request_container.get(TaskViewerService)

        creator_svc.add("Master AnyOf")
        viewer_svc.view(42)

        # Singleton test within the current scope
        is_same_object = creator_svc.writer is viewer_svc.reader
        print(f"\n[!] Are writer and reader the same physical DB object? {is_same_object}")

    container.close()

if __name__ == "__main__":
    main()