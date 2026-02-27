from dataclasses import dataclass
from typing import Protocol
from dishka import Provider, Scope, provide, make_container

# 1. Interfaces & Implementations
class PaymentGateway(Protocol):
    """Domain interface for payments."""
    def charge(self, amount: float) -> bool: ...

class StripePaymentGateway(PaymentGateway):
    """Physical implementation requiring network access."""
    def charge(self, amount: float) -> bool:
        print(f"      [Stripe] 💳 Real network call for ${amount}")
        return True

@dataclass
class OrderService:
    """Business logic requiring a payment gateway."""
    gateway: PaymentGateway

    def process_order(self, amount: float) -> None:
        print(f"  [OrderService] Processing order for ${amount}")
        success = self.gateway.charge(amount)
        if success:
            print("  [OrderService] ✅ Order successful")


# 2. Production Provider
class AppProvider(Provider):
    """Core provider for production environment."""
    scope = Scope.REQUEST

    gateway = provide(StripePaymentGateway, provides=PaymentGateway)
    service = provide(OrderService)


# 3. Test Isolation (Mocking)
class MockPaymentGateway(PaymentGateway):
    """Stub implementation for isolated testing."""
    def charge(self, amount: float) -> bool:
        print(f"      [Mock] 🧪 Faking successful charge for ${amount} (No network calls)")
        return True

class TestProvider(Provider):
    """Test provider containing isolated overrides."""
    scope = Scope.REQUEST

    # Explicitly instructs Dishka to replace the existing factory in the dependency graph
    mock_gateway = provide(MockPaymentGateway, provides=PaymentGateway, override=True)


# 4. Execution

def main() -> None:
    print("=== PRODUCTION ENVIRONMENT ===")
    prod_container = make_container(AppProvider())
    
    with prod_container() as request:
        service = request.get(OrderService)
        service.process_order(100.0)
        
    prod_container.close()

    print("\n=== TEST ENVIRONMENT ===")
    # Dishka merges providers. TestProvider safely overwrites the overridden dependencies.
    test_container = make_container(AppProvider(), TestProvider())
    
    with test_container() as request:
        service = request.get(OrderService)
        service.process_order(100.0)
        
    test_container.close()

if __name__ == "__main__":
    main()