import pytest
from app.chess.engine import _ACTIVE_POOLS


@pytest.fixture(scope="session", autouse=True)
def shutdown_stockfish_pools():
    yield
    for pool in list(_ACTIVE_POOLS):
        pool.close_all()
