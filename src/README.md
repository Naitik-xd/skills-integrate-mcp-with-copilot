# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities
- Create a student account and sign in or out
- View a student profile and enrolled activities
- Change a password after verifying the current password

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| POST   | `/auth/register`                                                  | Create a student account                                            |
| POST   | `/auth/login`                                                     | Sign in to a student account                                        |
| POST   | `/auth/logout`                                                    | Sign out of a student account                                       |
| GET    | `/students/me`                                                    | Get the signed-in student's profile and activities                  |
| POST   | `/students/me/password`                                           | Change the signed-in student's password                             |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

Activity data is stored in memory and resets when the server restarts. Student accounts are stored in the ignored `src/students.sqlite` database and persist between restarts. Passwords are stored as PBKDF2 hashes, not plaintext. Set `SESSION_SECRET` to a long, random value before deployment; configure `SESSION_COOKIE_SECURE=true` when serving over HTTPS. Student accounts are separate from teacher/admin permissions.
