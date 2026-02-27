from dataclasses import dataclass
from dishka import Provider, Scope, provide, make_container

@dataclass
class DatabasePool:
    """Database connection pool. Singleton for the entire application."""
    connection_string: str = "postgres://admin:pass@localhost:5432/tasks"

    def __post_init__(self) -> None:
        print("  [APP SCOPE] Database connection pool initialized (1 TIME)")

@dataclass
class TaskService:
    """Business logic for task tracking. Created per request."""
    db_pool: DatabasePool

    def __post_init__(self) -> None:
        print("  [REQUEST SCOPE] TaskService created (NEW INSTANCE)")

    def create_task(self, title: str) -> None:
        print(f"    -> Saving task '{title}' via pool: {self.db_pool.connection_string}")


class TaskProvider(Provider):

    @provide(scope=Scope.APP)
    def get_db_pool(self) -> DatabasePool:
        return DatabasePool()

    get_task_service =  provide(TaskService, scope=Scope.REQUEST)


def main() -> None:
    print("=== APP START ===")
    app_container = make_container(TaskProvider())

    print("\n=== INCOMING REQUEST 1 ===")
    with app_container() as request_1:
        service_1 = request_1.get(TaskService)
        service_1.create_task("Buy milk")

    print("\n=== INCOMING REQUEST 2 ===")
    with app_container() as request_2:
        service_2 = request_2.get(TaskService)
        service_2.create_task("Learn Dishka")

    print("\n=== APP SHUTDOWN ===")
    app_container.close()

if __name__ == "__main__":
    main()