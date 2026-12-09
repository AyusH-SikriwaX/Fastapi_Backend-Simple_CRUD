
import os
import unittest

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt

from fastapi.testclient import TestClient

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base
from fastapi_app import create_app
from models import UserDB


# Shared test setup for all test classes
class BaseTestCase(unittest.TestCase):

    def setUp(self):
        # Configure a test-only JWT secret
        self.env_patcher = patch.dict(
            os.environ,
            {"SECRET_KEY": "test-secret-key-for-authentication"}
        )
        self.env_patcher.start()

        # Create a separate in-memory database for this test
        self.test_engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )

        # Create database tables
        Base.metadata.create_all(bind=self.test_engine)

        # Create a session factory connected to the test database
        self.TestingSessionLocal = sessionmaker(
            bind=self.test_engine,
            autoflush=False,
            autocommit=False
        )

        # Inject the test database into the application
        self.app = create_app(
            session_factory=self.TestingSessionLocal
        )

        self.client = TestClient(self.app)

    def tearDown(self):
        # Close the client and dispose of the test database
        self.client.close()
        self.test_engine.dispose()
        self.env_patcher.stop()


# --------------------------------------------------
# ITEM CRUD TESTS
# --------------------------------------------------

class TestItemCRUD(BaseTestCase):

    def test_create_item_returns_created_item(self):
        response = self.client.post(
            "/items",
            json={"name": "Notebook", "description": "Grid paper"}
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {"id": 1, "name": "Notebook", "description": "Grid paper"}
        )

    def test_list_items_returns_created_items(self):
        self.client.post("/items", json={"name": "Notebook"})
        self.client.post("/items", json={"name": "Pen"})

        response = self.client.get("/items")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {"id": 1, "name": "Notebook", "description": None},
                {"id": 2, "name": "Pen", "description": None}
            ]
        )

    def test_get_item_returns_item_by_id(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.get("/items/1")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"id": 1, "name": "Notebook", "description": None}
        )

    def test_update_item_replaces_existing_item(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.put(
            "/items/1",
            json={"name": "Journal", "description": "Lined paper"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"id": 1, "name": "Journal", "description": "Lined paper"}
        )

        self.assertEqual(
            self.client.get("/items/1").json(),
            {"id": 1, "name": "Journal", "description": "Lined paper"}
        )

    def test_update_rejects_invalid_name_without_changing_item(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.put(
            "/items/1",
            json={"name": "   "}
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            self.client.get("/items/1").json(),
            {"id": 1, "name": "Notebook", "description": None}
        )

    def test_delete_item_returns_no_content_and_removes_item(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.delete("/items/1")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get("/items").json(), [])
        self.assertEqual(self.client.get("/items/1").status_code, 404)

    def test_create_item_rejects_whitespace_only_name(self):
        response = self.client.post(
            "/items",
            json={"name": "   "}
        )

        self.assertEqual(response.status_code, 422)

    def test_create_item_rejects_unrecognized_fields(self):
        response = self.client.post(
            "/items",
            json={
                "name": "Notebook",
                "descripton": "Misspelled field"
            }
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/items").json(), [])

    def test_update_item_rejects_unrecognized_fields_without_changing_item(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.put(
            "/items/1",
            json={
                "name": "Journal",
                "descripton": "Misspelled field"
            }
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            self.client.get("/items/1").json(),
            {"id": 1, "name": "Notebook", "description": None}
        )

    def test_missing_item_returns_not_found_for_read_update_and_delete(self):
        response = self.client.get("/items/99")
        self.assertEqual(response.status_code, 404)

        response = self.client.put(
            "/items/99",
            json={"name": "Notebook"}
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.delete("/items/99")
        self.assertEqual(response.status_code, 404)

    def test_each_app_has_isolated_database(self):
        engine_one = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )

        engine_two = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )

        Base.metadata.create_all(bind=engine_one)
        Base.metadata.create_all(bind=engine_two)

        SessionOne = sessionmaker(bind=engine_one)
        SessionTwo = sessionmaker(bind=engine_two)

        client_one = TestClient(create_app(SessionOne))
        client_two = TestClient(create_app(SessionTwo))

        try:
            response = client_one.post(
                "/items",
                json={"name": "Database One"}
            )

            self.assertEqual(response.status_code, 201)

            response = client_two.get("/items")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), [])

        finally:
            client_one.close()
            client_two.close()
            engine_one.dispose()
            engine_two.dispose()


# --------------------------------------------------
# AUTHENTICATION TESTS
# --------------------------------------------------

class TestAuthentication(BaseTestCase):

    def register_user(self, email="test@example.com", password="TestPassword123"):
        return self.client.post(
            "/auth/register",
            json={
                "email": email,
                "password": password
            }
        )

    def login_user(self, email="test@example.com", password="TestPassword123"):
        return self.client.post(
            "/auth/login",
            json={
                "email": email,
                "password": password
            }
        )

    def test_user_registration_successful(self):
        response = self.register_user()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["email"], "test@example.com")
        self.assertEqual(response.json()["id"], 1)

        # Password hash must never be returned to the client
        self.assertNotIn("hashed_password", response.json())

    def test_duplicate_email_registration_rejected(self):
        self.register_user()

        response = self.register_user()

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"],
            "Email already registered"
        )

    def test_password_is_stored_as_hash(self):
        self.register_user()

        # Retrieve the user directly from the test database
        with self.TestingSessionLocal() as db:
            user = db.scalar(
                select(UserDB).where(
                    UserDB.email == "test@example.com"
                )
            )

            self.assertIsNotNone(user)
            self.assertNotEqual(
                user.hashed_password,
                "TestPassword123"
            )

    def test_login_with_correct_credentials(self):
        self.register_user()

        response = self.login_user()

        self.assertEqual(response.status_code, 200)
        self.assertIn("access_token", response.json())
        self.assertEqual(response.json()["token_type"], "bearer")

    def test_login_with_incorrect_password_rejected(self):
        self.register_user()

        response = self.login_user(password="WrongPassword123")

        self.assertEqual(response.status_code, 401)

    def test_current_user_with_valid_token(self):
        self.register_user()

        login_response = self.login_user()
        token = login_response.json()["access_token"]

        response = self.client.get(
            "/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "test@example.com")
        self.assertEqual(response.json()["id"], 1)

    def test_current_user_without_token_rejected(self):
        response = self.client.get("/users/me")

        self.assertEqual(response.status_code, 401)

    def test_current_user_with_invalid_token_rejected(self):
        response = self.client.get(
            "/users/me",
            headers={"Authorization": "Bearer invalid.token.value"}
        )

        self.assertEqual(response.status_code, 401)

    def test_current_user_with_expired_token_rejected(self):
        # Create a JWT whose expiration time is in the past
        expired_payload = {
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
        }

        expired_token = jwt.encode(
            expired_payload,
            "test-secret-key-for-authentication",
            algorithm="HS256"
        )

        response = self.client.get(
            "/users/me",
            headers={"Authorization": f"Bearer {expired_token}"}
        )

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
