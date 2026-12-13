**FastAPI Backend (A simple CRUD Application)**

A backend application built using **FastAPI, SQLAlchemy and SQLite**, developed as a practical project to learn backend engineering, REST API development, database integration and automated testing.

It started as a simple CRUD application and has gradually evolved to include database integration, user registration, password hashing and JWT-based authentication. The goal is to understand how backend applications are structured and how their different components work together.

Features:-

**CRUD Operations**
- Create, read, update and delete items.
- REST API endpoints using FastAPI.
- Request validation using Pydantic.
- Appropriate HTTP status codes and error handling.

**Database Integration**
- SQLite for persistent data storage.
- SQLAlchemy ORM for database operations.
- Database models and session management.
- Separate in-memory databases for testing.

**User Authentication**
- User registration with email validation.
- Password hashing using Argon2.
- Password verification during login.
- JWT-based authentication using PyJWT.
- Access tokens with a 30-minute expiry.
- Protected user profile endpoint.
- Handling of duplicate accounts, invalid credentials and expired tokens.

**Testing**
- Automated tests using Python's `unittest`.
- CRUD and authentication endpoint testing.
- Password hashing and JWT validation tests.
- Database isolation testing.

Tech Stack:-

| Technology      | Usage               |
|-----------------|---------------------|
| Python          | Backend development |
| FastAPI         | API development     |
| SQLAlchemy      | Database ORM        |
| SQLite          | Database            |
| Pydantic        | Data validation     |
| pwdlib (Argon2) | Password hashing    |
| PyJWT           | JWT authentication  |
| Uvicorn         | Development server  |
| unittest        | Automated testing   | 

Project Structure:-

```text
fastapi-backend/
│
├── fastapi_app.py       # FastAPI application and endpoints
├── auth.py              # Password hashing and JWT utilities
├── database.py          # Database configuration and sessions
├── models.py            # SQLAlchemy models
├── init_db.py           # Database initialization
├── db_crud.py           # Standalone SQLAlchemy CRUD demo
├── test_fastapi_app.py  # Automated tests
├── requirements.txt     # Project dependencies
├── .gitignore
└── README.md
```

Getting Started:-

### 1. Clone the repository

```bash
git clone https://github.com/AyusH-SikriwaX/Fastapi_Backend-Simple_CRUD.git

cd Fastapi_Backend-Simple_CRUD
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the JWT secret

Generate a secret key:

```bash
openssl rand -hex 32
```

Set it as an environment variable:

```bash
export SECRET_KEY="your-generated-secret-key"
```

Keep this key private. Do not commit it to the repository.

### 5. Initialize the database

```bash
python init_db.py
```

### 6. Start the application

```bash
uvicorn fastapi_app:app --reload
```

The API will be available at:

- API: http://127.0.0.1:8000
- Swagger documentation: http://127.0.0.1:8000/docs

## API Endpoints

### Item CRUD

| Method | Endpoint | Description |
|---|---|---|
| POST | `/items` | Create an item |
| GET | `/items` | Get all items |
| GET | `/items/{item_id}` | Get an item by ID |
| PUT | `/items/{item_id}` | Update an item |
| DELETE | `/items/{item_id}` | Delete an item |

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/login` | Login and receive an access token |
| GET | `/users/me` | Get the current user's profile |

### How authentication works

1. A user registers with an email address and password.
2. The password is hashed using Argon2 before being stored.
3. The user logs in using their credentials.
4. The backend verifies the password and generates a JWT.
5. The client sends the token in the Authorization header when accessing protected endpoints.
6. FastAPI validates the token and identifies the user.

Authorization header:

```text
Authorization: Bearer <access_token>
```

Currently, `/users/me` is protected by authentication. The item CRUD endpoints are still public; restricting items to their respective owners is planned for a future milestone.

## Running Tests

Run the complete test suite:

```bash
python -m unittest -v test_fastapi_app
```

The current test suite contains 26 tests:

- 11 tests covering CRUD operations and database behaviour.
- 9 tests covering registration, login, password hashing and JWT authentication.
- 6 user specific authorization tests

## Development Progress

| Milestone | What was implemented |
|---|---|
| v1.0.0 | FastAPI CRUD operations, Pydantic validation, SQLite and SQLAlchemy integration |
| v2.0.0 | User registration, Argon2 password hashing, JWT authentication and automated authentication tests |
| v2.1.0 | User-specific item ownership, authenticated CRUD endpoints, ownership validation and cross-user access protection |

## What's Next?

We'll move towards separating the application into routers, services, schemas and database models instead of keeping everything in fastapi_app.py

Other planned improvements include PostgreSQL, database migrations, API architecture improvements, Docker, CI/CD and deployment.

This project is a work in progress, and I'll continue updating it as I implement and learn new backend concepts.
