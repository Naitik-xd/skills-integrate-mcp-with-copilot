"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from fastapi import Request
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware
from contextlib import contextmanager, closing
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets
import sqlite3

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

database_path = Path(os.environ.get(
    "STUDENT_DB_PATH", current_dir / "students.sqlite"))
password_iterations = 600_000
session_secret = os.environ.get("SESSION_SECRET") or secrets.token_urlsafe(32)
app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret,
    same_site="lax",
    https_only=os.environ.get("SESSION_COOKIE_SECURE", "").lower() == "true",
)


@contextmanager
def database_connection():
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_student_database():
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database_path)) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                grade TEXT NOT NULL,
                password_hash TEXT NOT NULL
            )
            """
        )
        connection.commit()


initialize_student_database()


class StudentRegistration(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=3, max_length=254)
    grade: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=12, max_length=128)


class StudentLogin(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


def normalize_email(email: str) -> str:
    normalized = email.strip().casefold()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    return normalized


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, password_iterations
    )
    return f"pbkdf2_sha256${password_iterations}${salt.hex()}${password_hash.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, hash_hex = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256" or int(iterations) != password_iterations:
            return False
        expected_hash = bytes.fromhex(hash_hex)
        actual_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual_hash, expected_hash)


def public_student(student: sqlite3.Row) -> dict:
    return {
        "name": student["name"],
        "email": student["email"],
        "grade": student["grade"],
    }


def require_student(request: Request) -> sqlite3.Row:
    email = request.session.get("student_email")
    if not email:
        raise HTTPException(status_code=401, detail="Please sign in")
    with closing(sqlite3.connect(database_path)) as connection:
        connection.row_factory = sqlite3.Row
        student = connection.execute(
            "SELECT email, name, grade, password_hash FROM students WHERE email = ?",
            (email,),
        ).fetchone()
    if student is None:
        request.session.clear()
        raise HTTPException(status_code=401, detail="Please sign in")
    return student


# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.post("/auth/register", status_code=201)
def register_student(registration: StudentRegistration, request: Request):
    email = normalize_email(registration.email)
    name = registration.name.strip()
    grade = registration.grade.strip()
    if not name or not grade:
        raise HTTPException(status_code=422, detail="Name and grade are required")

    try:
        with database_connection() as connection:
            connection.execute(
                "INSERT INTO students (email, name, grade, password_hash) VALUES (?, ?, ?, ?)",
                (email, name, grade, hash_password(registration.password)),
            )
    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409, detail="An account with this email already exists"
        ) from error

    request.session.clear()
    request.session["student_email"] = email
    return {
        "message": "Account created",
        "student": {"name": name, "email": email, "grade": grade},
    }


@app.post("/auth/login")
def login_student(credentials: StudentLogin, request: Request):
    email = normalize_email(credentials.email)
    with closing(sqlite3.connect(database_path)) as connection:
        connection.row_factory = sqlite3.Row
        student = connection.execute(
            "SELECT email, name, grade, password_hash FROM students WHERE email = ?",
            (email,),
        ).fetchone()
    if student is None or not verify_password(
        credentials.password, student["password_hash"] if student else ""
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    request.session.clear()
    request.session["student_email"] = email
    return {"message": "Signed in", "student": public_student(student)}


@app.post("/auth/logout")
def logout_student(request: Request):
    request.session.clear()
    return {"message": "Signed out"}


@app.get("/students/me")
def get_student_profile(request: Request):
    student = require_student(request)
    enrolled_activities = [
        {"name": name, "schedule": details["schedule"]}
        for name, details in activities.items()
        if student["email"] in details["participants"]
    ]
    return {
        **public_student(student),
        "activities": enrolled_activities,
    }


@app.post("/students/me/password")
def change_student_password(password_change: PasswordChange, request: Request):
    student = require_student(request)
    if not verify_password(password_change.current_password, student["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    with database_connection() as connection:
        connection.execute(
            "UPDATE students SET password_hash = ? WHERE email = ?",
            (hash_password(password_change.new_password), student["email"]),
        )
    request.session.clear()
    return {"message": "Password changed. Please sign in again."}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
