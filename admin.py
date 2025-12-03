from flask import Blueprint, render_template, flash, redirect, request, url_for
from flask_login import login_required, current_user

from forms import SchedulesForm, EditClassroomForm, EditUserForm, TeacherForm
from models import Teachers, Groups, Subjects, Classrooms, Schedules, Users
from __init__ import db
from views import get_classes_status

admin = Blueprint('admin', __name__, url_prefix='/')

@admin.route('/profile/<int:user_id>', methods=['GET', 'POST'])
@login_required
def profile(user_id):
    active_user = db.session.query(Users).get(user_id)
    user_schedule = []
    chart_data = []

    day_order = {
        'Понеділок': 1,
        'Вівторок': 2,
        'Середа': 3,
        'Четвер': 4,
        'Пʼятниця': 5,
        'Субота': 6
    }

    status_priority = {'busy': 0, 'soon': 1, 'free': 2}

    if active_user.id == 1:
        days = ['Понеділок', 'Вівторок', 'Середа', 'Четвер', 'Пʼятниця', 'Субота']
        rooms_data = {}

        schedules = (
            db.session.query(Classrooms.name, Classrooms.floor, Schedules.day)
            .join(Schedules)
            .all()
        )

        for room, floor, day in schedules:
            if room not in rooms_data:
                rooms_data[room] = {
                    "floor": floor,
                    "days": {d: 0 for d in days}
                }
            rooms_data[room]["days"][day] += 1

        def extract_room_number(name):
            import re
            digits = re.findall(r'\d+', str(name))
            if digits:
                return int(digits[0])
            return 9999

        sorted_rooms = sorted(
            rooms_data.items(),
            key=lambda x: (
                int(x[1]["floor"]) if str(x[1]["floor"]).isdigit() else 999,
                extract_room_number(x[0])
            )
        )

        chart_data = [["Аудиторія"] + days]
        for room, info in sorted_rooms:
            chart_data.append([room] + [info["days"][d] for d in days])

    else:
        if active_user.role == "студент":
            user_schedule = (
                db.session.query(Schedules)
                .filter_by(group_id=active_user.group_id)
                .join(Teachers)
                .join(Groups)
                .join(Subjects)
                .order_by(Schedules.day, Schedules.start_time)
                .all()
            )
        elif active_user.role == "викладач":
            user_schedule = (
                db.session.query(Schedules)
                .filter_by(teacher_id=active_user.teacher_id)
                .join(Teachers)
                .join(Groups)
                .join(Subjects)
                .order_by(Schedules.day, Schedules.start_time)
                .all()
            )

        get_classes_status(user_schedule)

        user_schedule = sorted(
            user_schedule,
            key=lambda item: (
                status_priority.get(item.status, 2),
                day_order.get(item.day, 99),
                item.start_time
            )
        )

    return render_template(
        'profile.html',
        user=active_user,
        user_schedule=user_schedule,
        chart_data=chart_data
    )



def normalize_strong(s: str) -> str:
    if not s:
        return ""
    return "".join(s.split()).lower()

def find_existing_by_normalized(model, attr_name: str, raw_value: str):
    target_norm = normalize_strong(raw_value)
    if not target_norm:
        return None

    items = db.session.query(model).all()

    for item in items:
        current_value = getattr(item, attr_name, "")
        current_norm = normalize_strong(current_value)
        if current_norm == target_norm:
            return item
    return None


@admin.route('/add-schedule-items', methods=['GET', 'POST'])
@admin.route('/add-schedule-items/<int:classroom_id>', methods=['GET', 'POST'])
@login_required
def schedule_entry(classroom_id=None):
    return add_schedule(classroom_id)


def add_schedule(classroom_id=None):
    form = SchedulesForm()

    if classroom_id:
        classroom = db.session.query(Classrooms).get(classroom_id)
        if request.method == 'GET':
            form.classroom_name.data = classroom.name
    else:
        classroom = None

    teachers = db.session.query(Teachers).all()
    groups = db.session.query(Groups).all()
    subjects = db.session.query(Subjects).all()
    classrooms = db.session.query(Classrooms).all()

    if form.validate_on_submit():
        subject_original = form.subject_name.data.strip()
        teacher_original = form.teacher_name.data.strip()
        group_original = form.group_name.data.strip()
        classroom_original = form.classroom_name.data.strip()

        subject_raw = normalize_strong(subject_original)
        teacher_raw = normalize_strong(teacher_original)
        group_raw = normalize_strong(group_original)
        classroom_raw = normalize_strong(classroom_original)

        subject = find_existing_by_normalized(Subjects, "name", subject_raw)
        if not subject:
            subject = Subjects(name=subject_original)
            db.session.add(subject)
            db.session.commit()

        teacher = find_existing_by_normalized(Teachers, "full_name", teacher_raw)
        if not teacher:
            teacher = Teachers(full_name=teacher_original)
            db.session.add(teacher)
            db.session.commit()

        group = find_existing_by_normalized(Groups, "name", group_raw)
        if not group:
            group = Groups(name=group_original)
            db.session.add(group)
            db.session.commit()

        classroom = find_existing_by_normalized(Classrooms, "name", classroom_raw)
        if not classroom:
            classroom = Classrooms(name=classroom_original)
            db.session.add(classroom)
            db.session.commit()

        def overlap(start1, end1, start2, end2):
            return start1 < end2 and start2 < end1

        new_day = form.day.data
        new_start = form.start_time.data
        new_end = form.end_time.data
        errors = []

        # Перевірка аудиторії
        room_conflicts = db.session.query(Schedules).filter_by(
            day=new_day,
            classroom_id=classroom.id
        ).all()
        for cls in room_conflicts:
            if overlap(new_start, new_end, cls.start_time, cls.end_time):
                errors.append(
                    f"Аудиторія '{classroom.name}' зайнята з {cls.start_time.strftime('%H:%M')} до {cls.end_time.strftime('%H:%M')} в {cls.day} парою {cls.subject.name}."
                )

        # Перевірка групи
        group_conflicts = db.session.query(Schedules).filter_by(
            day=new_day,
            group_id=group.id
        ).all()
        for cls in group_conflicts:
            if overlap(new_start, new_end, cls.start_time, cls.end_time):
                errors.append(f"Група '{group.name}' має пару в {cls.day} з {cls.start_time.strftime('%H:%M')} до {cls.end_time.strftime('%H:%M')} з предмету {cls.subject.name}.")

        # Перевірка викладача
        teacher_conflicts = db.session.query(Schedules).filter_by(
            day=new_day,
            teacher_id=teacher.id
        ).all()
        for cls in teacher_conflicts:
            if overlap(new_start, new_end, cls.start_time, cls.end_time):
                errors.append(
                    f"Викладач '{teacher.full_name}' має пару в {cls.day} з {cls.start_time.strftime('%H:%M')} до {cls.end_time.strftime('%H:%M')} з предмету {cls.subject.name}."
                )

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('add_schedule.html', form=form, teachers=teachers, groups=groups, subjects=subjects, classrooms=classrooms)

        schedule = Schedules(
            day=form.day.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data,
            subject_id=subject.id,
            teacher_id=teacher.id,
            group_id=group.id,
            classroom_id=classroom.id
        )

        try:
            db.session.add(schedule)
            db.session.commit()
            flash('Розклад було доповнено.', 'success')
            return redirect('/add-schedule-items')
        except Exception as e:
            print(e)
            flash('Розклад НЕ було доповнено.', 'danger')

    else:
        if request.method == "POST":
            flash('Розклад не доповнено.', 'danger')

    return render_template('add_schedule.html',
                           form=form,
                           teachers=teachers,
                           groups=groups,
                           subjects=subjects,
                           classrooms=classrooms)


@admin.route('/delete-classroom/<int:classroom_id>', methods=['GET', 'POST'])
@login_required
def delete_classroom(classroom_id):
    if current_user.id == 1:
        classroom_to_delete = db.session.query(Classrooms).get(classroom_id)
        schedules_to_delete =db.session.query(Schedules).filter_by(classroom_id=classroom_id).all()

        for schedule in schedules_to_delete:
            db.session.delete(schedule)

        db.session.delete(classroom_to_delete)
        db.session.commit()
        flash(f'Аудиторія "{classroom_to_delete.name}" була успішно видалена!', 'success')
        return redirect('/')
    return None


@admin.route('/edit-classroom/<int:classroom_id>', methods=['GET', 'POST'])
@login_required
def edit_classroom(classroom_id):
    if current_user.id == 1:
        types = sorted({t[0] for t in db.session.query(Classrooms.type).all() if t[0] is not None})
        floors = sorted({f[0] for f in db.session.query(Classrooms.floor).all() if f[0] is not None})

        classroom_to_edit = db.session.query(Classrooms).get(classroom_id)
        old_name = classroom_to_edit.name
        if request.method == "GET":
            form = EditClassroomForm(obj=classroom_to_edit)
        else:
            form = EditClassroomForm()

        if form.validate_on_submit():
            # Перевіряємо, чи існує інша аудиторія з таким номером
            existing = db.session.query(Classrooms).filter(
                Classrooms.name == form.name.data,
                Classrooms.id != classroom_id # виключаємо ту, яку редагуємо
            ).first()

            if existing:
                flash(
                    f'Аудиторія "{existing.name}" уже існує зі своїм розкладом. '
                    f'Змініть номер та спробуйте ще раз.',
                    'danger'
                )
                return render_template(
                    'edit_classroom.html',
                    form=form,
                    classroom=classroom_to_edit,
                    types=types,
                    floors=floors
                )

            try:
                db.session.query(Classrooms).filter_by(id=classroom_id).update(dict(
                    name=form.name.data,
                    type=form.type.data,
                    floor=form.floor.data,
                ))
                db.session.commit()

                if old_name != classroom_to_edit.name:
                    flash(f'Аудиторія "{old_name}" була успішно відредагована! Тепер це {classroom_to_edit.name}.',
                        'success')
                else:
                    flash(f'Аудиторія "{old_name}" була успішно відредагована!',
                        'success')
                return redirect('/')

            except Exception as e:
                print("Помилка оновлення:", e)
                flash("Аудиторію не оновлено!", "danger")

        return render_template(
            'edit_classroom.html',
            form=form,
            classroom=classroom_to_edit,
            types=types,
            floors=floors
        )
    return None


@admin.route('/delete-schedule/<int:schedule_id>', methods=['GET', 'POST'])
@login_required
def delete_schedule(schedule_id):
    if current_user.id == 1:
        schedule_to_delete = db.session.query(Schedules).get(schedule_id)
        classroom_id = schedule_to_delete.classroom_id

        db.session.delete(schedule_to_delete)
        db.session.commit()
        flash(f'Запис було успішно видалено!', 'success')
        return redirect(url_for('views.classroom_schedule', classroom_id=classroom_id))
    return None


@admin.route('/edit-schedule/<int:schedule_id>', methods=['GET', 'POST'])
@login_required
def edit_schedule(schedule_id):
    schedule = db.session.query(Schedules).get_or_404(schedule_id)
    form = SchedulesForm(
        day=schedule.day,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        subject_name=schedule.subject.name,
        teacher_name=schedule.teacher.full_name,
        group_name=schedule.group.name,
        classroom_name=schedule.classroom.name
    )

    teachers = db.session.query(Teachers).all()
    groups = db.session.query(Groups).all()
    subjects = db.session.query(Subjects).all()
    classrooms = db.session.query(Classrooms).all()

    if form.validate_on_submit():
        subject_original = form.subject_name.data.strip()
        teacher_original = form.teacher_name.data.strip()
        group_original = form.group_name.data.strip()
        classroom_original = form.classroom_name.data.strip()

        subject_raw = normalize_strong(subject_original)
        teacher_raw = normalize_strong(teacher_original)
        group_raw = normalize_strong(group_original)
        classroom_raw = normalize_strong(classroom_original)

        subject = find_existing_by_normalized(Subjects, "name", subject_raw)
        if not subject:
            subject = Subjects(name=subject_original)
            db.session.add(subject)
            db.session.commit()

        teacher = find_existing_by_normalized(Teachers, "full_name", teacher_raw)
        if not teacher:
            teacher = Teachers(full_name=teacher_original)
            db.session.add(teacher)
            db.session.commit()

        group = find_existing_by_normalized(Groups, "name", group_raw)
        if not group:
            group = Groups(name=group_original)
            db.session.add(group)
            db.session.commit()

        classroom = find_existing_by_normalized(Classrooms, "name", classroom_raw)
        if not classroom:
            classroom = Classrooms(name=classroom_original)
            db.session.add(classroom)
            db.session.commit()

        def overlap(start1, end1, start2, end2):
            return start1 < end2 and start2 < end1

        new_day = form.day.data
        new_start = form.start_time.data
        new_end = form.end_time.data
        errors = []

        room_conflicts = db.session.query(Schedules).filter(
            Schedules.day == new_day,
            Schedules.classroom_id == classroom.id,
            Schedules.id != schedule.id
        ).all()
        for cls in room_conflicts:
            if overlap(new_start, new_end, cls.start_time, cls.end_time):
                errors.append(
                    f"Аудиторія {classroom.name} зайнята у {cls.day} з {cls.start_time.strftime('%H:%M')} до {cls.end_time.strftime('%H:%M')} ({cls.subject.name})."
                )

        group_conflicts = db.session.query(Schedules).filter(
            Schedules.day == new_day,
            Schedules.group_id == group.id,
            Schedules.id != schedule.id
        ).all()
        for cls in group_conflicts:
            if overlap(new_start, new_end, cls.start_time, cls.end_time):
                errors.append(
                    f"Група {group.name} має іншу пару у {cls.day} з {cls.start_time.strftime('%H:%M')} до {cls.end_time.strftime('%H:%M')} ({cls.subject.name})."
                )

        teacher_conflicts = db.session.query(Schedules).filter(
            Schedules.day == new_day,
            Schedules.teacher_id == teacher.id,
            Schedules.id != schedule.id
        ).all()
        for cls in teacher_conflicts:
            if overlap(new_start, new_end, cls.start_time, cls.end_time):
                errors.append(
                    f"Викладач {teacher.full_name} має пару у {cls.day} з {cls.start_time.strftime('%H:%M')} до {cls.end_time.strftime('%H:%M')} ({cls.subject.name})."
                )

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('edit_schedule.html', form=form, schedule=schedule, teachers=teachers, groups=groups, subjects=subjects, classrooms=classrooms)

        schedule.day = new_day
        schedule.start_time = new_start
        schedule.end_time = new_end
        schedule.subject_id = subject.id
        schedule.teacher_id = teacher.id
        schedule.group_id = group.id
        schedule.classroom_id = classroom.id

        try:
            db.session.commit()
            flash("Запис розкладу оновлено!", "success")
            render_template('edit_schedule.html', form=form, schedule=schedule, teachers=teachers, groups=groups, subjects=subjects, classrooms=classrooms)
        except Exception as e:
            print(e)
            flash("Помилка редагування.", "danger")

    else:
        if request.method == "POST":
            flash('Запис не відредаговано.', 'danger')

    return render_template('edit_schedule.html', form=form, schedule=schedule, teachers=teachers, groups=groups, subjects=subjects, classrooms=classrooms)


@admin.route('/users')
@login_required
def display_customers():
    if current_user.id == 1:
        users = (
            db.session.query(Users)
            .order_by(Users.date_joined.desc())
            .all()
        )
        return render_template('users.html', users=users, form=None)
    else:
        return None



@admin.route('/delete-user/<int:user_id>', methods=['GET', 'POST'])
@login_required
def delete_customer(user_id):
    if current_user.id == 1:
        users_to_delete = db.session.query(Users).get(user_id)

        db.session.delete(users_to_delete)
        db.session.commit()
        flash(f'Користувача "{users_to_delete.name}" видалено успішно!', 'success')
        return redirect('/users')
    else:
        return None

@admin.route('/edit-user/<int:user_id>', methods=['GET', 'POST'])
@login_required
def edit_customer(user_id):
    if current_user.id != 1:
        flash('У вас немає прав редагувати користувачів', 'danger')
        return redirect('/')

    user_to_edit = db.session.query(Users).get_or_404(user_id)

    form = EditUserForm()
    groups = db.session.query(Groups).order_by(Groups.name).all()
    teachers = db.session.query(Teachers).order_by(Teachers.full_name).all()

    if request.method == 'GET':
        form.role.data = user_to_edit.role

        if getattr(user_to_edit, 'group', None):
            form.group_name.data = user_to_edit.group.name
        if getattr(user_to_edit, 'teacher', None):
            form.teacher_name.data = user_to_edit.teacher.full_name

        return render_template(
            'edit_user.html',
            form=form,
            user=user_to_edit,
            groups=groups,
            teachers=teachers
        )

    if form.validate_on_submit():
        role = form.role.data

        if role == 'студент' and not form.group_name.data:
            flash('Для ролі "студент" потрібно обрати його групу.', 'danger')
        elif role == 'викладач' and not form.teacher_name.data:
            flash('Для ролі "викладач" потрібно обрати його ім`я.', 'danger')
        else:
            user_to_edit.role = role

            if role == 'студент':
                group = db.session.query(Groups).filter_by(
                    name=form.group_name.data.strip()
                ).first()
                if not group:
                    flash('Такої групи немає в базі.', 'danger')
                    return render_template(
                        'edit_user.html',
                        form=form,
                        user=user_to_edit,
                        groups=groups,
                        teachers=teachers
                    )

                user_to_edit.group_id = group.id
                if hasattr(user_to_edit, 'teacher_id'):
                    user_to_edit.teacher_id = None

            elif role == 'викладач':
                teacher = db.session.query(Teachers).filter_by(
                    full_name=form.teacher_name.data.strip()
                ).first()
                if not teacher:
                    flash('Такого викладача немає в базі.', 'danger')
                    return render_template(
                        'edit_user.html',
                        form=form,
                        user=user_to_edit,
                        groups=groups,
                        teachers=teachers
                    )

                user_to_edit.teacher_id = teacher.id
                if hasattr(user_to_edit, 'group_id'):
                    user_to_edit.group_id = None

            db.session.commit()
            flash(f'Користувача "{user_to_edit.username}" відредаговано успішно!', 'success')
            users = (
                db.session.query(Users)
                .order_by(Users.date_joined.desc())
                .all()
            )
            return render_template('users.html', users=users, form=None)

    return render_template(
        'edit_user.html',
        form=form,
        user=user_to_edit,
        groups=groups,
        teachers=teachers
    )

UA_ORDER = "а б в г ґ д е є ж з и і ї й к л м н о п р с т у ф х ц ч ш щ ю я".split()
UA_INDEX = {char: i for i, char in enumerate(UA_ORDER)}

def ua_key(name):
    name = name.lower()
    return [UA_INDEX.get(ch, 999) for ch in name]


@admin.route('/teachers')
@login_required
def display_teachers():
    if current_user.id == 1:
        teachers = db.session.query(Teachers).all()
        teachers = sorted(teachers, key=lambda t: ua_key(t.full_name))
        return render_template('teachers.html', teachers=teachers, form=None)
    else:
        return None


@admin.route('/delete-teacher/<int:teacher_id>', methods=['POST'])
@login_required
def delete_teacher(teacher_id):
    if current_user.id != 1:
        return redirect('/')

    teacher_obj = db.session.query(Teachers).get(teacher_id)
    schedules = db.session.query(Schedules).filter_by(teacher_id=teacher_obj.id).all()
    for item in schedules:
        db.session.delete(item)

    if teacher_obj:
        db.session.delete(teacher_obj)

    db.session.commit()
    flash(f'Викладача "{teacher_obj.full_name}" успішно видалено разом із його розкладом!', 'success')
    return redirect('/teachers')

@admin.route('/edit-teacher/<int:teacher_id>', methods=['GET', 'POST'])
@login_required
def edit_teacher(teacher_id):
    positions = sorted({f[0] for f in db.session.query(Teachers.position).all() if f[0] is not None})
    if current_user.id != 1:
        flash("У вас немає прав редагувати викладачів.", "danger")
        return redirect('/teachers')

    teacher = db.session.query(Teachers).get(teacher_id)
    if not teacher:
        flash("Викладача не знайдено.", "danger")
        return redirect('/teachers')

    form = TeacherForm()
    if request.method == "GET":
        form.full_name.data = teacher.full_name
        if teacher.position is not None:
            form.position.data = teacher.position

    if form.validate_on_submit():
        original_name = form.full_name.data.strip()
        normalized = normalize_strong(original_name)

        # Чи існує вже викладач з таким імʼям?
        existing_teacher = find_existing_by_normalized(Teachers, "full_name", normalized)

        if existing_teacher and existing_teacher.id != teacher.id:
            flash(f"Викладач з таким ім`ям уже існує!", "danger")
            return render_template('edit_teacher.html', form=form, teacher=teacher, positions=positions)

        old_name = teacher.full_name
        teacher.full_name = original_name
        teacher.position = form.position.data
        db.session.commit()

        schedules = db.session.query(Schedules).filter_by(teacher_id=teacher.id).all()
        for item in schedules:
            pass
        db.session.commit()
        flash(f"Викладача оновлено.", "success")
        return redirect('/teachers')

    return render_template(
        'edit_teacher.html',
        form=form,
        teacher=teacher,
        positions=positions
    )
