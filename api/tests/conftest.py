# Pytest configuration for API tests
import pytest

# Register custom marks
def pytest_configure(config):
    config.addinivalue_line(
        "markers", "integration: mark test as integration test (runs with real models on GPU)"
    )
