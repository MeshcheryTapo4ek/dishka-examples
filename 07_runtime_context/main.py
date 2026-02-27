from dataclasses import dataclass
from dishka import Provider, Scope, provide, make_container, from_context

# 1. External World Objects
@dataclass
class HttpRequest:
    """
    Emulates a request object from a web framework.
    Not created in the provider; it arrives from the network.
    """
    path: str
    current_user_id: int

@dataclass
class ReportService:
    request: HttpRequest

    def __post_init__(self) -> None:
        print("    [Business Logic] ReportService successfully created!")

    def generate(self) -> str:
        print(f"    [Business Logic] Generating report for user ID: {self.request.current_user_id}")
        return f"Report for {self.request.path} is ready."


# 3. Provider
class AppProvider(Provider):
    scope=Scope.REQUEST
    request = from_context(provides=HttpRequest)
    
    service = provide(ReportService)


def main() -> None:
    print("=== APP INITIALIZATION ===")
    container = make_container(AppProvider())

    print("\n=== INCOMING HTTP REQUEST 1 ===")
    incoming_request_1 = HttpRequest(path="/reports/sales", current_user_id=42)

    # Context injection: Pass a dictionary where Key is the Type and Value is the instance.
    with container({HttpRequest: incoming_request_1}) as request_container:
        service = request_container.get(ReportService)
        service.generate()

    print("\n=== INCOMING HTTP REQUEST 2 ===")
    incoming_request_2 = HttpRequest(path="/reports/users", current_user_id=99)

    with container({HttpRequest: incoming_request_2}) as request_container:
        service = request_container.get(ReportService)
        service.generate()

    container.close()


if __name__ == "__main__":
    main()