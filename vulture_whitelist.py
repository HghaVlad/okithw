"""Public entry points and attributes used dynamically by mocks and pytest."""

from unittest.mock import Mock

from ru.hse.client.Client import Client
from tests.ru.hse.client.TestServerClientSystem import TestServerClientSystem

Client
Mock.return_value
Mock.side_effect
TestServerClientSystem.server_for_tests
