"""Database models. SQLite by default; SQL Server via SQLAlchemy + pyodbc."""
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus

from sqlalchemy import create_engine, ForeignKey, String, Integer, Float, DateTime, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB = BASE_DIR / 'edu_support_demo.sqlite3'
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///' + str(DEFAULT_DB))
# Optional SSMS-compatible backend: supply IDSS_SQLSERVER_SERVER (e.g. .\\SQLEXPRESS)
# and create IDSS_SQLSERVER_DB in SSMS before launching the app.
if os.getenv('IDSS_SQLSERVER_SERVER'):
    host = os.environ['IDSS_SQLSERVER_SERVER']
    name = os.getenv('IDSS_SQLSERVER_DB', 'EDU_SUPPORT_DEMO')
    driver = os.getenv('IDSS_ODBC_DRIVER', 'ODBC Driver 18 for SQL Server')
    username = os.getenv('IDSS_SQLSERVER_USER')
    password = os.getenv('IDSS_SQLSERVER_PASSWORD')
    creds = (f'UID={username};PWD={password};' if username and password else 'Trusted_Connection=yes;')
    connection = (f'DRIVER={{{driver}}};SERVER={host};DATABASE={name};'
                  f'{creds}TrustServerCertificate=yes;')
    DATABASE_URL = 'mssql+pyodbc:///?odbc_connect=' + quote_plus(connection)
connect_args = {'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False)


class Student(Base):
    __tablename__ = 'students'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    programme: Mapped[str] = mapped_column(String(120), nullable=False)
    cohort: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class MetricSnapshot(Base):
    __tablename__ = 'metric_snapshots'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey('students.id'), nullable=False)
    attendance_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    assessment_avg: Mapped[float | None] = mapped_column(Float, nullable=True)
    missing_assignments: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lms_active_days_14: Mapped[int | None] = mapped_column(Integer, nullable=True)
    course_progress_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, nullable=False)
    recorded_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)


class RiskAssessment(Base):
    __tablename__ = 'risk_assessments'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey('students.id'), nullable=False)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey('metric_snapshots.id'), nullable=False)
    model_version: Mapped[str] = mapped_column(String(60), nullable=False)
    probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    band: Mapped[str] = mapped_column(String(30), nullable=False)
    explanation_json: Mapped[str] = mapped_column(Text, nullable=False)
    recommendations_json: Mapped[str] = mapped_column(Text, nullable=False)
    assessed_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, nullable=False)


class Intervention(Base):
    __tablename__ = 'interventions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey('students.id'), nullable=False)
    advisor_id: Mapped[int] = mapped_column(ForeignKey('users.id'), nullable=False)
    action_type: Mapped[str] = mapped_column(String(100), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    follow_up_date: Mapped[str | None] = mapped_column(String(12), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default='open', nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AuditEvent(Base):
    __tablename__ = 'audit_events'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    detail: Mapped[str] = mapped_column(String(400), nullable=False)
    happened_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, nullable=False)
