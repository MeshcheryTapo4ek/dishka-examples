from dataclasses import dataclass
from dishka import Provider, Scope, provide_all, make_container

@dataclass
class UserRepository:
    """Handles user data persistence."""
    
    def __post_init__(self) -> None:
        print("  [DB] UserRepository created")

@dataclass
class TaskRepository:
    """Handles task data persistence."""
    
    def __post_init__(self) -> None:
        print("  [DB] TaskRepository created")

@dataclass
class SettingsRepository:
    """Handles system settings data persistence."""
    
    def __post_init__(self) -> None:
        print("  [DB] SettingsRepository created")


@dataclass
class UserService:
    """Business operations related to users."""
    repo: UserRepository
    settings_repo: SettingsRepository

    def __post_init__(self) -> None:
        print("  [Business] UserService created")

@dataclass
class TaskService:
    """Business operations related to tasks. Requires multiple repositories."""
    task_repo: TaskRepository
    settings_repo: SettingsRepository

    def __post_init__(self) -> None:
        print("  [Business] TaskService created")

class AppProvider(Provider):
    repos = provide_all(
        UserRepository,
        TaskRepository,
        SettingsRepository,
        scope=Scope.REQUEST
    )

    services = provide_all(
        UserService,
        TaskService,
        scope=Scope.REQUEST
    )

def main() -> None:
    container = make_container(AppProvider())

    print("=== REQUEST 1: UserService is needed ===")
    with container() as request_1:
        request_1.get(UserService)

    print("\n=== REQUEST 2: TaskService is needed ===")
    with container() as request_2:
        request_2.get(TaskService)

    container.close()

if __name__ == "__main__":
    main()