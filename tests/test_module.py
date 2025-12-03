import pytest
from datetime import time

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from forms import SignUpForm, SchedulesForm, EditClassroomForm


@pytest.fixture
def no_csrf_app(app):
    app.config["WTF_CSRF_ENABLED"] = False
    return app


# однакові паролі -> форма валідна
def test_signup_form_valid(app):
    with app.test_request_context():
        form = SignUpForm(
            email="test@example.com",
            username="Yulia",
            password1="12345",
            password2="12345"
        )
        assert form.validate() is True


def test_schedules_form_block_digits_in_subject(app):
    with app.test_request_context():
        form = SchedulesForm(
            day="Понеділок",
            start_time=time(10, 0),
            end_time=time(11, 0),
            subject_name="Math101",
            teacher_name="Петренко Петро",
            group_name="К-102",
            classroom_name="101"
        )
        assert form.validate() is False
        assert "Назва предмету не повинна містити цифри." in form.subject_name.errors[0]


def test_schedules_form_end_time_validation(app):
    with app.test_request_context():
        form = SchedulesForm(
            day="Вівторок",
            start_time=time(12, 0),
            end_time=time(11, 0),
            subject_name="Українська мова",
            teacher_name="Іваненко Іван",
            group_name="К-101",
            classroom_name="203"
        )
        assert form.validate() is False
        assert "Кінцевий час не може бути раніший, ніж початковий" in form.end_time.errors[0]


def test_edit_classroom_form_valid(app):
    with app.test_request_context():
        form = EditClassroomForm(
            name="101",
            type="лекційна",
            floor="2"
        )
        assert form.validate() is True


def test_email_invalid(app):
    with app.test_request_context():
        form = SignUpForm(
            email="",
            username="Yulia",
            password1="111",
            password2="111"
        )
        assert form.validate() is False

def test_get_classroom_status_soon(app):
    from views import get_classroom_status
    from datetime import datetime, timedelta

    class Dummy:
        pass

    with app.test_request_context():
        now = datetime.now()
        item = Dummy()
        item.day = "Четвер"
        item.start_time = (now - timedelta(minutes=20)).time()
        item.end_time = (now + timedelta(minutes=5)).time() # <10 хв

        status = get_classroom_status([item])
        assert status == "soon"


def test_get_classroom_status_busy(app):
    from views import get_classroom_status
    from datetime import datetime, timedelta

    class Dummy:
        pass

    with app.test_request_context():
        now = datetime.now()
        item = Dummy()
        item.day = "Четвер"
        item.start_time = (now - timedelta(minutes=20)).time()
        item.end_time = (now + timedelta(minutes=30)).time()

        status = get_classroom_status([item])
        assert status == "busy"


def test_get_classroom_status_free_outside_time(app):
    from views import get_classroom_status
    from datetime import datetime, time

    class Dummy:
        pass

    with app.test_request_context():
        now = datetime.now()
        item = Dummy()
        item.day = now.strftime("%A")
        item.day = "Четвер" # сьогоднійшній день

        # Пара з 17:00 до 18:00, а зараз не в цей час
        item.start_time = time(17, 0)
        item.end_time = time(18, 0)

        status = get_classroom_status([item])
        assert status == "free"


def test_normalize_strong(app):
    from admin import normalize_strong

    with app.test_request_context():
        assert normalize_strong("  ПрИв Іт  ") == "привіт"


def test_find_existing_by_normalized(app):
    from admin import find_existing_by_normalized
    from models import Subjects
    from __init__ import db

    with app.test_request_context():
        subj = Subjects(name="Математика")
        db.session.add(subj)
        db.session.commit()

        found = find_existing_by_normalized(Subjects, "name", "  мАтЕматИка ")
        assert found is not None
        assert found.name == "Математика"


def test_delete_classroom(client, login_admin, db):
    from models import Classrooms

    room = Classrooms(name="101", type="лекційна", floor="2")
    db.session.add(room)
    db.session.commit()

    response = client.get(f"/delete-classroom/{room.id}", follow_redirects=True)

    assert response.status_code == 200




# команда у терміналі pytest -q