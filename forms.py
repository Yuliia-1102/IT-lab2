from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, EmailField, SubmitField, SelectField, TimeField
from wtforms.validators import DataRequired, length, ValidationError, Regexp, Optional


class SignUpForm(FlaskForm):
    email = EmailField('Email', validators=[DataRequired()])
    username = StringField('Username', validators=[DataRequired(), length(min=2)])
    password1 = PasswordField('Вкажи свій пароль', validators=[DataRequired(), length(min=2)])
    password2 = PasswordField('Підтверди свій пароль', validators=[DataRequired(), length(min=2)])
    submit = SubmitField('Sign up')

class LoginForm(FlaskForm):
    email = EmailField('Email', validators=[DataRequired()])
    password = PasswordField('Вкажи свій пароль', validators=[DataRequired(), length(min=2)])
    submit = SubmitField('Log in')

class PasswordChangeForm(FlaskForm):
    current_password = PasswordField('Теперішній пароль', validators=[DataRequired(), length(min=2)])
    new_password = PasswordField('Новий пароль', validators=[DataRequired(), length(min=2)])
    confirm_new_password = PasswordField('Підтверди свій новий пароль', validators=[DataRequired(), length(min=2)])
    change_password = SubmitField('Змінити пароль')

class SchedulesForm(FlaskForm):
    day = SelectField(
        'День',
        choices=[
            ('Понеділок', 'Понеділок'),
            ('Вівторок', 'Вівторок'),
            ('Середа', 'Середа'),
            ('Четвер', 'Четвер'),
            ('Пʼятниця', 'Пʼятниця'),
            ('Субота', 'Субота')
        ],
        validators=[DataRequired()]
    )

    start_time = TimeField('Початок', validators=[DataRequired()])
    end_time = TimeField('Кінець', validators=[DataRequired()])

    subject_name = StringField(
        'Предмет',
        validators=[
            DataRequired(),
            Regexp(r'^[^\d]*$', message='Назва предмету не повинна містити цифри.')
        ]
    )
    teacher_name = StringField(
        'Викладач',
        validators=[
            DataRequired(),
            Regexp(r'^[^\d]*$', message='ПІБ не повинен містити цифри.')
        ]
    )
    group_name = StringField('Група', validators=[DataRequired()])
    classroom_name = StringField('Аудиторія', validators=[DataRequired()])

    submit = SubmitField('Доповнити розклад')
    submit_two = SubmitField('Редагувати запис')

    def validate_end_time(self, field):
        if self.start_time.data and self.end_time.data:
            if self.end_time.data <= self.start_time.data:
                raise ValidationError("Кінцевий час не може бути раніший, ніж початковий")


class EditClassroomForm(FlaskForm):
    name = StringField('Вкажіть номер аудиторії', validators=[DataRequired(), length(min=2)])
    type = StringField('Вкажіть тип аудиторії', validators=[length(min=2)])
    floor = StringField('Вкажіть поверх', validators=[length(min=1)])
    submit = SubmitField('Зберегти')

class EditUserForm(FlaskForm):
    role = StringField('Вкажіть роль користувача',
                       validators=[DataRequired()])
    group_name = StringField('Вкажіть групу студента',
                             validators=[Optional()])
    teacher_name = StringField('Вкажіть ім`я викладача',
                               validators=[Optional()])
    submit = SubmitField('Зберегти')

class TeacherForm(FlaskForm):
    full_name = StringField('Вкажіть ім`я викладача', validators=[DataRequired(), length(min=2)])
    position = StringField(
        'Вкажіть позицію викладача',
        validators=[Optional(), length(min=2)]
    )
    submit = SubmitField('Зберегти')