import pytest
import asyncio
import os
import sys

# Ensure polaris directory is in path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import startup_db

def pytest_configure(config):
    """Run database initialization before any test collects or runs."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
    loop.run_until_complete(startup_db())
