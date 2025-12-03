from flask import Blueprint, render_template, flash, redirect, send_from_directory, request
from werkzeug.utils import secure_filename
from forms import LoginForm, SignUpForm, PasswordChangeForm
from models import Users, Classrooms, Schedules
from __init__ import db
from flask_login import login_user, login_required, logout_user

auth = Blueprint('auth', __name__)


@auth.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data

        user = db.session.query(Users).filter_by(email=email).first()

        if user:
            if user.verify_password(password=password):
                login_user(user) # Зберігає ID користувача в сесії, Flask-Login запам'ятовує
                return redirect('/')
            else:
                flash('Неправильний пароль!', 'danger')
        else:
            form.email.data = ''
            flash('Акаунту не існує. Спершу зареєструйтесь.', 'danger')

    return render_template('login.html', form=form)


@auth.route('/sign-up', methods=['GET', 'POST'])
def sign_up():
    form = SignUpForm()
    if form.validate_on_submit():
        email = form.email.data
        username = form.username.data
        password1 = form.password1.data
        password2 = form.password2.data

        if password1 == password2:
            new_user = Users()
            new_user.username = username
            new_user.email = email
            new_user.password = password2 # хешування паролю

            existing_email = db.session.query(Users).filter_by(email=email).first()
            existing_username = db.session.query(Users).filter_by(username=username).first()

            if existing_email:
                form.email.data = ''
                flash('Така пошта вже зареєстрована. Оберу іншу.', 'danger')
            if existing_username:
                form.username.data = ''
                flash('Юзернейм вже існує. Обери інший.', 'danger')

            try:
                db.session.add(new_user)
                db.session.commit()
                flash('Акаунт успішно створено! Можеш тепер log in.', 'success')
                return redirect('/login')
            except Exception as e:
                print(e)
                if not existing_email or not existing_username:
                    print('Щось пішло не так. Акаунт не створено.')

        else:
            flash('Пароль різні. Спробуй ще раз.', 'danger')

    return render_template('signup.html', form=form)


@auth.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    logout_user()
    return redirect('/')

@auth.route('/change-password/<int:user_id>', methods=['GET', 'POST'])
@login_required
def change_password(user_id):
    form = PasswordChangeForm()
    user = db.session.query(Users).get(user_id)

    if form.validate_on_submit():
        current_password = form.current_password.data
        new_password = form.new_password.data
        confirm_new_password = form.confirm_new_password.data

        if user.verify_password(current_password):
            if new_password == confirm_new_password:
                user.password = confirm_new_password
                db.session.commit()
                flash('Пароль оновлено.', 'success')
                return render_template('profile.html', user=user, form=form)
            else:
                flash('Паролі не збігаються.', 'danger')
        else:
            flash('Неправильний пароль до акаунту.', 'danger')

    return render_template('change_password.html', form=form)

