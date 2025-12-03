from typing import Optional
import datetime

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, DateTime, ForeignKeyConstraint, Integer, PrimaryKeyConstraint, String, Time, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from werkzeug.security import generate_password_hash, check_password_hash


class Base(DeclarativeBase):
    pass


class Classrooms(Base):
    __tablename__ = 'classrooms'
    __table_args__ = (
        CheckConstraint("type::text = ANY (ARRAY['лекційна'::character varying, 'компʼютерна'::character varying]::text[])", name='classrooms_type_check'),
        PrimaryKeyConstraint('id', name='classrooms_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[Optional[str]] = mapped_column(String(50))
    floor: Mapped[Optional[int]] = mapped_column(Integer)

    schedules: Mapped[list['Schedules']] = relationship('Schedules', back_populates='classroom')


class Groups(Base):
    __tablename__ = 'groups'
    __table_args__ = (
        CheckConstraint('course >= 1 AND course <= 6', name='groups_course_check'),
        PrimaryKeyConstraint('id', name='groups_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    course: Mapped[Optional[int]] = mapped_column(Integer)

    schedules: Mapped[list['Schedules']] = relationship('Schedules', back_populates='group')
    users: Mapped[list['Users']] = relationship('Users', back_populates='group')


class Subjects(Base):
    __tablename__ = 'subjects'
    __table_args__ = (
        CheckConstraint("type::text = ANY (ARRAY['лекція'::character varying, 'практика'::character varying, 'семінар'::character varying, 'лабораторна'::character varying]::text[])", name='subjects_type_check'),
        PrimaryKeyConstraint('id', name='subjects_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[Optional[str]] = mapped_column(String(50))

    schedules: Mapped[list['Schedules']] = relationship('Schedules', back_populates='subject')


class Teachers(Base):
    __tablename__ = 'teachers'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='teachers_pkey'),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    position: Mapped[Optional[str]] = mapped_column(String(100))

    schedules: Mapped[list['Schedules']] = relationship('Schedules', back_populates='teacher')
    users: Mapped[list['Users']] = relationship('Users', back_populates='teacher')


class Schedules(Base):
    __tablename__ = 'schedules'
    __table_args__ = (
        CheckConstraint('end_time > start_time', name='schedules_check'),
        ForeignKeyConstraint(['classroom_id'], ['classrooms.id'], ondelete='CASCADE', name='schedules_classroom_id_fkey'),
        ForeignKeyConstraint(['group_id'], ['groups.id'], ondelete='CASCADE', name='schedules_group_id_fkey'),
        ForeignKeyConstraint(['subject_id'], ['subjects.id'], ondelete='CASCADE', name='schedules_subject_id_fkey'),
        ForeignKeyConstraint(['teacher_id'], ['teachers.id'], ondelete='CASCADE', name='schedules_teacher_id_fkey'),
        PrimaryKeyConstraint('id', name='schedules_pkey')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    classroom_id: Mapped[int] = mapped_column(Integer, nullable=False)
    group_id: Mapped[int] = mapped_column(Integer, nullable=False)
    teacher_id: Mapped[int] = mapped_column(Integer, nullable=False)
    subject_id: Mapped[int] = mapped_column(Integer, nullable=False)
    day: Mapped[str] = mapped_column(String(20), nullable=False)
    start_time: Mapped[datetime.time] = mapped_column(Time, nullable=False)
    end_time: Mapped[datetime.time] = mapped_column(Time, nullable=False)

    classroom: Mapped['Classrooms'] = relationship('Classrooms', back_populates='schedules')
    group: Mapped['Groups'] = relationship('Groups', back_populates='schedules')
    subject: Mapped['Subjects'] = relationship('Subjects', back_populates='schedules')
    teacher: Mapped['Teachers'] = relationship('Teachers', back_populates='schedules')


class Users(Base, UserMixin):
    __tablename__ = 'users'
    __table_args__ = (
        ForeignKeyConstraint(['group_id'], ['groups.id'], ondelete='SET NULL', name='users_group_id_fkey'),
        ForeignKeyConstraint(['teacher_id'], ['teachers.id'], ondelete='SET NULL', name='users_teacher_id_fkey'),
        PrimaryKeyConstraint('id', name='users_pkey'),
        UniqueConstraint('email', name='users_email_key')
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    role: Mapped[Optional[str]] = mapped_column(String(20))
    date_joined: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('now()'))
    group_id: Mapped[Optional[int]] = mapped_column(Integer)
    teacher_id: Mapped[Optional[int]] = mapped_column(Integer)
    password_hash: Mapped[Optional[str]] = mapped_column(String(300))

    group: Mapped[Optional['Groups']] = relationship('Groups', back_populates='users')
    teacher: Mapped[Optional['Teachers']] = relationship('Teachers', back_populates='users')

    @property
    def password(self):
        raise AttributeError('Password is not a readable attribute')

    @password.setter
    def password(self, password):
        self.password_hash = generate_password_hash(password=password)

    def verify_password(self, password):
        return check_password_hash(self.password_hash, password=password)