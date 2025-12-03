import pytest
from flask_login import login_user

@pytest.fixture(scope="session")
def app():
    from __init__ import create_app, db as _db
    app = create_app()

    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tests/db/test.db'
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {}
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['LOGIN_DISABLED'] = False   # дозволяємо flask-login працювати

    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def db(app):
    from __init__ import db as _db
    return _db


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def login_admin(client, db):
    from models import Users

    admin = Users(
        id=1,
        username="admin",
        email="admin@example.com",
        role="admin",
        password_hash="12345"
    )
    db.session.add(admin)
    db.session.commit()

    # Логінимо адміна саме в client'і
    with client.session_transaction() as sess:
        sess['_user_id'] = str(admin.id)
        sess['_fresh'] = True

    return admin
