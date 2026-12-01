FastAPI Backend (A simple CRUD Application)

A backend application built using **FastAPI, SQLAlchemy and SQLite**, developed as a practical project to learn backend engineering, REST API development, database integration and automated testing.

Features:

- RESTful CRUD operations for managing items
- Request validation using Pydantic
- SQLite database integration
- SQLAlchemy ORM for database operations
- Database session management using FastAPI dependencies
- Automated API tests using `unittest`
- Isolated in-memory databases for testing

Technology Stack:

| Technology | Purpose                                |
|------------|----------------------------------------|
| Python     | Backend programming language           |
| FastAPI    | REST API framework                     |
| SQLAlchemy | ORM and database operations            |
| SQLite     | Relational database                    |
| Pydantic   | Request validation and response models |
| Uvicorn    | ASGI server                            |
| HTTPX      | API testing client                     |
| unittest   | Automated testing                      |


Project Structure:

fastapi-backend/

|── fastapi_app.py  (FastAPI application and API endpoints)

|── database.py  (Database engine and session configuration)

|── models.py  (SQLAlchemy database models)

|── init_db.py  (Database initialization)

|── db_crud.py  (Standalone SQLAlchemy CRUD demonstration)

|── test_fastapi_app.py  (Automated API tests)

|── requirements.txt  (Project dependencies)

|── .gitignore

|── README.md


Installation and Setup:

  1. Clone the repository: git clone <YOUR_GITHUB_REPOSITORY_URL>
                           cd fastapi-backend

  2. Create a virtual environment: python3 -m venv .venv
  Activate it(macOS/Linux): source .venv/bin/activate

  3. Install dependencies: pip install -r requirements.txt


Running the Application:

Start the development server: uvicorn fastapi_app:app --reload

The application runs locally at: `http://127.0.0.1:8000`

Interactive API documentation: `http://127.0.0.1:8000/docs`


API Endpoints:

| Method | Endpoint           | Description             |
|--------|--------------------|-------------------------|
| POST   | `/items`           | Create an item          |
| GET    | `/items`           | Retrieve all items      |
| GET    | `/items/{item_id}` | Retrieve an item by ID  |
| PUT    | `/items/{item_id}` | Update an existing item |
| DELETE | `/items/{item_id}` | Delete an item          |


Running Tests:

Execute the automated test suite: python -m unittest -v test_fastapi_app


The test suite currently contains 11 tests covering:

- Item creation and retrieval
- Item updates and deletion
- Request validation
- Invalid and missing resources
- Database isolation between application instances


Project Status:

Current stage: FastAPI CRUD API with persistent SQLite storage and automated testing.

This project is actively being developed as part of a practical backend engineering learning journey.
