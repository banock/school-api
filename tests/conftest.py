from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.clock import FixedClock
from app.main import create_app

PARIS = ZoneInfo("Europe/Paris")


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(datetime(2026, 12, 14, 10, 0, tzinfo=PARIS))  # un lundi, 10h00


@pytest.fixture
def client(clock: FixedClock) -> TestClient:
    return TestClient(create_app(clock=clock))
