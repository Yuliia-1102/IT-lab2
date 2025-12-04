import pytest
from datetime import time

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from forms import SignUpForm, SchedulesForm, EditClassroomForm, TeacherForm


@pytest.fixture
def no_csrf_app(app):
    app.config["WTF_CSRF_ENABLED"] = False
    return app


# Валідність форми при однакових паролях
def test_signup_form_valid(app):
    with app.test_request_context():
        form = SignUpForm(
            email="test@example.com",
            username="Yulia",
            password1="12345",
            password2="12345"
        )
        assert form.validate() is True

# Заборона цифр у назві предмету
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


# Кінець не може бути раніше початку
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


# Форма аудиторії валідна
def test_edit_classroom_form_valid(app):
    with app.test_request_context():
        form = EditClassroomForm(
            name="101",
            type="лекційна",
            floor="2"
        )
        assert form.validate() is True


# Email не може бути порожнім
def test_email_invalid(app):
    with app.test_request_context():
        form = SignUpForm(
            email="",
            username="Yulia",
            password1="111",
            password2="111"
        )
        assert form.validate() is False


# День не може бути None
def test_schedules_form_empty_day(app):
    with app.test_request_context():
        form = SchedulesForm(
            day=None,
            start_time=time(9, 0),
            end_time=time(10, 0),
            subject_name="Фізика",
            teacher_name="Іванов К",
            group_name="К-15",
            classroom_name="101"
        )
        assert not form.validate()
        assert form.day.errors


# Порожня аудиторія не може бути
def test_schedules_form_missing_classroom(app):
    with app.test_request_context():
        form = SchedulesForm(
            day="Середа",
            start_time=time(9, 0),
            end_time=time(10, 0),
            subject_name="Англійська",
            teacher_name="Марченко Марія",
            group_name="ІПЗ-12",
            classroom_name=""
        )
        assert not form.validate()
        assert form.classroom_name.errors


# Порожнє імʼя викладача не може бути
def test_teacher_form_missing_full_name(app):
    with app.test_request_context():
        form = TeacherForm(
            full_name="",
            position="доцент"
        )
        assert not form.validate()
        assert form.full_name.errors


# Статус soon, якщо < 10 хв до кінця пари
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


# Статус busy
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

# Статус free (поза часом пари)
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


# Нормалізація рядка
def test_normalize_strong(app):
    from admin import normalize_strong

    with app.test_request_context():
        assert normalize_strong("  ПрИв Іт  ") == "привіт"


# Пошук нормалізованого рядка
def test_find_existing_by_normalized(app, db):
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


# Видалення аудиторії
def test_delete_classroom(client, db):
    from models import Classrooms

    room = Classrooms(name="101", type="лекційна", floor="2")
    db.session.add(room)
    db.session.commit()

    response = client.get(f"/delete-classroom/{room.id}", follow_redirects=True)
    assert response.status_code == 200


# Видалення кількох користувачів
def test_delete_users(app, db):
    from models import Users
    from __init__ import db

    with app.test_request_context():
        # Створюємо кількох користувачів
        u1 = Users(username="user1", role="студент", email="EMAIL122")
        u2 = Users(username="user2", role="викладач", email="EMAIL222")
        u3 = Users(username="user3", role="студент", email="EMAIL322")
        db.session.add_all([u1, u2, u3])
        db.session.commit()

        users_before = db.session.query(Users).count()
        db.session.delete(u1)
        db.session.delete(u2)
        db.session.delete(u3)
        db.session.commit()

        users_after = db.session.query(Users).count()
        assert users_after < users_before


# Дублювання назви аудиторії
def test_edit_classroom_duplicate_name(app, db, client):
    client = app.test_client()
    from models import Classrooms, Users
    from __init__ import db
    from flask_login import login_user

    with app.test_request_context():
        # логін адміністратора
        admin = db.session.get(Users, 1)
        login_user(admin)

        r1 = Classrooms(name="101", type="лекційна", floor="1")
        r2 = Classrooms(name="102", type="компʼютерна", floor="2")
        db.session.add_all([r1, r2])
        db.session.commit()

        with client.session_transaction() as sess:
            sess["_user_id"] = "1"

        response = client.post(
            f"/edit-classroom/{r2.id}",
            data={"name": "101", "type": "семінарська", "floor": "2"},
            follow_redirects=True
        )

        assert "уже існує".encode("utf-8") in response.data


# Каскадне видалення розкладу
def test_delete_teacher_deletes_schedule(app, db, client):
    from models import Users, Teachers, Groups, Subjects, Classrooms, Schedules
    from flask_login import login_user
    client = app.test_client()

    with app.test_request_context():
        admin = db.session.get(Users, 1)
        login_user(admin)

        teacher = Teachers(full_name="Іван Степаненко")
        group = Groups(name="К-11")
        subj = Subjects(name="Історія")
        room = Classrooms(name="202", type="лекційна", floor="2")

        db.session.add_all([teacher, group, subj, room])
        db.session.commit()

        sched = Schedules(
            day="Середа",
            start_time="12:00",
            end_time="13:30",
            subject_id=subj.id,
            teacher_id=teacher.id,
            group_id=group.id,
            classroom_id=room.id
        )
        db.session.add(sched)
        db.session.commit()

        resp = client.post(f"/delete-teacher/{teacher.id}", follow_redirects=True)
        assert db.session.get(Teachers, teacher.id) is None
        assert db.session.query(Schedules).filter_by(teacher_id=teacher.id).count() == 0
        assert "успішно видалено".encode("utf-8") in resp.data


# Дубль імені викладача
def test_edit_teacher_duplicate_name(app, db, client):
    from models import Users, Teachers
    from flask_login import login_user
    client = app.test_client()

    with app.test_request_context():
        admin = db.session.get(Users, 1)
        login_user(admin)

        t1 = Teachers(full_name="Анна Антоненко")
        t2 = Teachers(full_name="Марія Петренко")
        db.session.add_all([t1, t2])
        db.session.commit()

        resp = client.post(
            f"/edit-teacher/{t2.id}",
            data={"full_name": "Анна Антоненко", "position": "доцент"},
            follow_redirects=True
        )

        assert "уже існує".encode("utf-8") in resp.data


# Успішний логін
def test_login_success(app, db, client):
    from models import Users

    # Створюємо тестового користувача
    user = Users(username="testuser", email="teohouom@fef.ddd")
    user.password = "12345"  # set password
    db.session.add(user)
    db.session.commit()

    response = client.post(
        "/login",
        data={"email": "test@example.com", "password": "12345"},
        follow_redirects=False
    )

    # редирект на головну сторінку
    assert response.status_code == 302
    assert response.location.endswith("/")
    db.session.delete(user)
    db.session.commit()


# Невірний пароль
def test_login_wrong_password(app, db, client):
    from models import Users

    user = Users(email="user@example.com", username="User")
    user.password = "correctpass"
    db.session.add(user)
    db.session.commit()

    response = client.post(
        "/login",
        data={"email": "user@example.com", "password": "wrongpass"},
        follow_redirects=True
    )

    assert "Неправильний пароль!".encode("utf-8") in response.data
    db.session.delete(user)
    db.session.commit()


# команда у терміналі pytest -q