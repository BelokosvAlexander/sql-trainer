from app import create_app
from app.db import init_app_db


app = create_app()
with app.app_context():
    init_app_db()
    print(f"Служебная база готова: {app.config['DATABASE']}")
