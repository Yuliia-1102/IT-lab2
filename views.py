from datetime import datetime, timedelta

from flask import Blueprint, render_template, flash, url_for, redirect, request
from __init__ import db
from models import Classrooms, Schedules, Teachers, Groups, Subjects

views = Blueprint('views', __name__)

DAY_MAP = {
    "Monday": "Понеділок",
    "Tuesday": "Вівторок",
    "Wednesday": "Середа",
    "Thursday": "Четвер",
    "Friday": "Пʼятниця",
    "Saturday": "Субота"
}

# витягуємо всі аудиторії для першої сторінки
@views.route('/')
def classrooms_list():
    classrooms = db.session.query(Classrooms).all()

    def extract_room_number(name):
        import re
        digits = re.findall(r'\d+', str(name))
        if digits:
            return int(digits[0])
        return 9999

    data = []
    for c in classrooms:
        schedule = db.session.query(Schedules).filter_by(classroom_id=c.id).all()
        status = get_classroom_status(schedule)

        data.append({
            "classroom": c,
            "status": status
        })

    status_priority = {
        "busy": 0,
        "soon": 1,
        "free": 2
    }

    data = sorted(
        data,
        key=lambda x: (
            status_priority.get(x["status"], 99),
            int(x["classroom"].floor) if str(x["classroom"].floor).isdigit() else 999,
            extract_room_number(x["classroom"].name)
        )
    )

    return render_template('classrooms_list.html', data=data, form=None)


def get_classroom_status(schedule):
    now = datetime.now()
    current_day_en = now.strftime("%A") # Monday
    current_day_ua = DAY_MAP[current_day_en] # Понеділок
    current_time = now.time()

    for item in schedule:
        if item.day == current_day_ua:
            if item.start_time <= current_time <= item.end_time: # якщо зараз пара йде
                end_dt = datetime.combine(now.date(), item.end_time) # чи скоро закінчиться (пише коли 10 хв залишається до кінця пари)
                if end_dt - now <= timedelta(minutes=10):
                    return "soon"
                return "busy"
    return "free"


# витягуємо розклад обраної аудиторії
@views.route('/classrooms/<int:classroom_id>')
def classroom_schedule(classroom_id):
    classroom = db.session.query(Classrooms).filter_by(id=classroom_id).first()
    if not classroom:
        flash('Аудиторію не знайдено', category='danger')
        return redirect(url_for('views.classrooms_list'))

    schedule = (
        db.session.query(Schedules)
        .filter_by(classroom_id=classroom_id)
        .order_by(Schedules.day, Schedules.start_time)
        .all()
    )

    now = datetime.now()
    current_day = DAY_MAP[now.strftime("%A")]

    get_classes_status(schedule)
    classroom_status = get_classroom_status(schedule)

    # Групування за днями
    days_order = ["Понеділок", "Вівторок", "Середа", "Четвер", "Пʼятниця", "Субота"]

    grouped = {day: [] for day in days_order}
    for item in schedule:
        grouped[item.day].append(item)

    # Перемістити сьогоднішній день у початок списку
    sorted_days = [current_day] + [d for d in days_order if d != current_day]

    return render_template(
        'classroom_schedule.html',
        classroom=classroom,
        schedule=schedule,
        classroom_status=classroom_status,
        grouped=grouped,
        sorted_days=sorted_days, form=None
    )


def get_classes_status(schedule):
    now = datetime.now()
    current_day = DAY_MAP[now.strftime("%A")]
    current_time = now.time()

    for item in schedule:
        if item.day == current_day and item.start_time <= current_time <= item.end_time:
            end_dt = datetime.combine(now.date(), item.end_time)
            if end_dt - now <= timedelta(minutes=10):
                item.status = "soon"
            else:
                item.status = "busy"
        else:
            item.status = "free"


@views.route('/search', methods=['GET', 'POST'])
def search():
    results = []
    search_query = None

    if request.method == 'POST':
        search_query = request.form.get('search', '').strip()

        if search_query:
            like_query = f"%{search_query}%"

            results = (
                db.session.query(Schedules)
                .join(Teachers, Schedules.teacher_id == Teachers.id)
                .join(Groups, Schedules.group_id == Groups.id)
                .join(Subjects, Schedules.subject_id == Subjects.id)
                .filter(
                    db.or_(
                        Teachers.full_name.ilike(like_query),
                        Groups.name.ilike(like_query),
                        Subjects.name.ilike(like_query)
                    )
                )
                .order_by(Schedules.day, Schedules.start_time)
                .all()
            )
            get_classes_status(results)

            day_order = {
                'Понеділок': 1,
                'Вівторок': 2,
                'Середа': 3,
                'Четвер': 4,
                'Пʼятниця': 5,
                'Субота': 6
            }
            status_priority = {'busy': 0, 'soon': 1, 'free': 2}
            results = sorted(
                results,
                key=lambda item: (
                    status_priority.get(item.status, 2),
                    day_order.get(item.day, 99),
                    item.start_time
                )
            )

    return render_template(
        'search.html',
        schedule=results,
        search_query=search_query, form=None
    )