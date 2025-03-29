import os
import shutil

def get_db_path():
    """Returns the correct database path based on the environment."""
    if os.environ.get('VERCEL_ENV') == 'production':
        tmp_db_path = "/tmp/database.db"
        initial_db_path = "data/database.db"

        if not os.path.exists(tmp_db_path) and os.path.exists(initial_db_path):
            shutil.copy(initial_db_path, tmp_db_path)

        return tmp_db_path
    return "data/database.db"
