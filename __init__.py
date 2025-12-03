from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

from models import Users

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'qwerty'

    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:160411@localhost:5432/IT-lab2'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'  # Показує сторінку для входу, якщо користувач неавторизований (without login_required)
    login_manager.login_message_category = "warning"  # У 'Please log in to access this page' тепер є категорія

    @login_manager.user_loader  # завжди викликається, коли current_user хочемо знайти
    def load_user(id):
        return db.session.query(Users).get(int(id))

    from auth import auth
    from admin import admin
    from views import views
    app.register_blueprint(views, url_prefix='/')
    app.register_blueprint(auth, url_prefix='/')
    app.register_blueprint(admin)

    with app.app_context():
        try:
            db.session.execute(text('SELECT 1'))
            print("Connected to PostgreSQL!")
        except Exception as e:
            print("DB connection error:", e)

    return app
