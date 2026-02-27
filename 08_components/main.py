from dataclasses import dataclass
from typing import Annotated
from dishka import Provider, Scope, provide, make_container, FromComponent

# 1. Infrastructure
@dataclass
class DatabasePool:
    """Database connection pool."""
    dsn: str

# 2. Business Logic Layer
@dataclass
class WriteService:
    """Requires connection specifically to the Master database."""
    pool: Annotated[DatabasePool, FromComponent("master")]

    def write_data(self) -> None:
        print(f"  [WriteService] Writing to: {self.pool.dsn}")

@dataclass
class ReadService:
    """Requires connection specifically to the Replica database."""
    pool: Annotated[DatabasePool, FromComponent("replica")]

    def read_data(self) -> None:
        print(f"  [ReadService] Reading from: {self.pool.dsn}")


class MasterProvider(Provider):
    """Provides dependencies for the 'master' component namespace."""
    scope = Scope.APP
    component = "master"

    @provide
    def get_pool(self) -> DatabasePool:
        return DatabasePool("postgres://master-node:5432/db")


class ReplicaProvider(Provider):
    """Provides dependencies for the 'replica' component namespace."""
    scope = Scope.APP
    component = "replica"

    @provide
    def get_pool(self) -> DatabasePool:
        return DatabasePool("postgres://replica-node:5432/db")


class AppProvider(Provider):
    """Provides core application services (default namespace)."""
    scope = Scope.APP

    write_service = provide(WriteService)
    read_service = provide(ReadService)


def main() -> None:
    container = make_container(
        MasterProvider(),
        ReplicaProvider(),
        AppProvider()
    )

    print("=== EXECUTING COMPONENT-SPECIFIC LOGIC ===")
    
    writer = container.get(WriteService)
    writer.write_data()
    
    reader = container.get(ReadService)
    reader.read_data()

    container.close()

if __name__ == "__main__":
    main()