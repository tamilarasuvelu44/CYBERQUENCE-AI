"""Force every pytest module onto a local disposable SQLite database before imports."""

import os

os.environ["CYBERQUENCE_TESTING"] = "1"
os.environ["DATABASE_URL"] = "sqlite:///./test_cyberquence.db"
os.environ["DIRECT_URL"] = ""
os.environ["ENVIRONMENT"] = "development"
