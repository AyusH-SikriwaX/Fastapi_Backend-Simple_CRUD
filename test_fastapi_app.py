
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


# --------------------------------------------------
# SHARED TEST SETUP
# --------------------------------------------------

class BaseTestCase(unittest.TestCase):

    def setUp(self):
        self.env_patcher = patch.dict(
            os.environ,
            {"SECRET_KEY": "test-secret-key-for-authentication"}
        )
        self.env_patcher.start()

        self.test_engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )

        Base.metadata.create_all(bind=self.test_engine)

        self.TestingSessionLocal = sessionmaker(
            bind=self.test_engine,
            autoflush=False,
            autocommit=False
        )

        self.app = create_app(
            session_factory=self.TestingSessionLocal
        )

        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.test_engine.dispose()
        self.env_patcher.stop()

    def register_and_login(
        self,
        email="test@example.com",
        password="TestPassword123"
    ):
        register_response = self.client.post(
            "/auth/register",
            json={
                "email": email,
                "password": password
            }
        )

        self.assertEqual(register_response.status_code, 201)

        login_response = self.client.post(
            "/auth/login",
            json={
                "email": email,
                "password": password
            }
        )

        self.assertEqual(login_response.status_code, 200)

        token = login_response.json()["access_token"]

        return {
            "Authorization": f"Bearer {token}"
        }


# --------------------------------------------------
# ITEM CRUD TESTS
# --------------------------------------------------

class TestItemCRUD(BaseTestCase):

    def setUp(self):
        super().setUp()

        self.auth_headers = self.register_and_login()

    def test_create_item_returns_created_item(self):
        response = self.client.post(
            "/items",
            json={"name": "Notebook", "description": "Grid paper"},
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {
                "id": 1,
                "name": "Notebook",
                "description": "Grid paper"
            }
        )

    def test_list_items_returns_created_items(self):
        self.client.post(
            "/items",
            json={"name": "Notebook"},
            headers=self.auth_headers
        )

        self.client.post(
            "/items",
            json={"name": "Pen"},
            headers=self.auth_headers
        )

        response = self.client.get(
            "/items",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {"id": 1, "name": "Notebook", "description": None},
                {"id": 2, "name": "Pen", "description": None}
            ]
        )

    def test_get_item_returns_item_by_id(self):
        self.client.post(
            "/items",
            json={"name": "Notebook"},
            headers=self.auth_headers
        )

        response = self.client.get(
            "/items/1",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"id": 1, "name": "Notebook", "description": None}
        )

    def test_update_item_replaces_existing_item(self):
        self.client.post(
            "/items",
            json={"name": "Notebook"},
            headers=self.auth_headers
        )

        response = self.client.put(
            "/items/1",
            json={
                "name": "Journal",
                "description": "Lined paper"
            },
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "id": 1,
                "name": "Journal",
                "description": "Lined paper"
            }
        )

        self.assertEqual(
            self.client.get(
                "/items/1",
                headers=self.auth_headers
            ).json(),
            {
                "id": 1,
                "name": "Journal",
                "description": "Lined paper"
            }
        )

    def test_update_rejects_invalid_name_without_changing_item(self):
        self.client.post(
            "/items",
            json={"name": "Notebook"},
            headers=self.auth_headers
        )

        response = self.client.put(
            "/items/1",
            json={"name": "   "},
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 422)

        self.assertEqual(
            self.client.get(
                "/items/1",
                headers=self.auth_headers
            ).json(),
            {"id": 1, "name": "Notebook", "description": None}
        )

    def test_delete_item_returns_no_content_and_removes_item(self):
        self.client.post(
            "/items",
            json={"name": "Notebook"},
            headers=self.auth_headers
        )

        response = self.client.delete(
            "/items/1",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 204)

        self.assertEqual(
            self.client.get(
                "/items",
                headers=self.auth_headers
            ).json(),
            []
        )

        self.assertEqual(
            self.client.get(
                "/items/1",
                headers=self.auth_headers
            ).status_code,
            404
        )

    def test_create_item_rejects_whitespace_only_name(self):
        response = self.client.post(
            "/items",
            json={"name": "   "},
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 422)

    def test_create_item_rejects_unrecognized_fields(self):
        response = self.client.post(
            "/items",
            json={
                "name": "Notebook",
                "descripton": "Misspelled field"
            },
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 422)

        self.assertEqual(
            self.client.get(
                "/items",
                headers=self.auth_headers
            ).json(),
            []
        )

    def test_update_item_rejects_unrecognized_fields_without_changing_item(self):
        self.client.post(
            "/items",
            json={"name": "Notebook"},
            headers=self.auth_headers
        )

        response = self.client.put(
            "/items/1",
            json={
                "name": "Journal",
                "descripton": "Misspelled field"
            },
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 422)

        self.assertEqual(
            self.client.get(
                "/items/1",
                headers=self.auth_headers
            ).json(),
            {"id": 1, "name": "Notebook", "description": None}
        )

    def test_missing_item_returns_not_found_for_read_update_and_delete(self):
        response = self.client.get(
            "/items/99",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.put(
            "/items/99",
            json={"name": "Notebook"},
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 404)

        response = self.client.delete(
            "/items/99",
            headers=self.auth_headers
        )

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
                "/auth/register",
                json={
                    "email": "one@example.com",
                    "password": "Password123"
                }
            )
            self.assertEqual(response.status_code, 201)

            login_one = client_one.post(
                "/auth/login",
                json={
                    "email": "one@example.com",
                    "password": "Password123"
                }
            )

            headers_one = {
                "Authorization": (
                    f"Bearer {login_one.json()['access_token']}"
                )
            }

            response = client_one.post(
                "/items",
                json={"name": "Database One"},
                headers=headers_one
            )

            self.assertEqual(response.status_code, 201)

            response = client_two.get("/items")

            # Authentication is required in the second app too
            self.assertEqual(response.status_code, 401)

            response = client_two.post(
                "/auth/register",
                json={
                    "email": "two@example.com",
                    "password": "Password123"
                }
            )
            self.assertEqual(response.status_code, 201)

            login_two = client_two.post(
                "/auth/login",
                json={
                    "email": "two@example.com",
                    "password": "Password123"
                }
            )

            headers_two = {
                "Authorization": (
                    f"Bearer {login_two.json()['access_token']}"
                )
            }

            response = client_two.get(
                "/items",
                headers=headers_two
            )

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

    def register_user(
        self,
        email="test@example.com",
        password="TestPassword123"
    ):
        return self.client.post(
            "/auth/register",
            json={
                "email": email,
                "password": password
            }
        )

    def login_user(
        self,
        email="test@example.com",
        password="TestPassword123"
    ):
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

        self.assertNotIn("hashed_password", response.json())

    def test_duplicate_email_registration_rejected(self):
        self.register_user()

        response = self.register_user()

        self.assertEqual(response.status_code, 409)

    def test_password_is_stored_as_hash(self):
        self.register_user()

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

        response = self.login_user(
            password="WrongPassword123"
        )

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


# --------------------------------------------------
# AUTHORIZATION / OWNERSHIP TESTS
# --------------------------------------------------

class TestItemAuthorization(BaseTestCase):

    def setUp(self):
        super().setUp()

        self.user_a_headers = self.register_and_login(
            email="usera@example.com"
        )

        self.user_b_headers = self.register_and_login(
            email="userb@example.com"
        )

    def create_item(self, name, headers):
        return self.client.post(
            "/items",
            json={"name": name},
            headers=headers
        )

    def test_items_require_authentication(self):
        endpoints = [
            ("GET", "/items"),
            ("POST", "/items"),
            ("GET", "/items/1"),
            ("PUT", "/items/1"),
            ("DELETE", "/items/1")
        ]

        for method, endpoint in endpoints:
            if method == "GET":
                response = self.client.get(endpoint)
            elif method == "POST":
                response = self.client.post(
                    endpoint,
                    json={"name": "Notebook"}
                )
            elif method == "PUT":
                response = self.client.put(
                    endpoint,
                    json={"name": "Notebook"}
                )
            else:
                response = self.client.delete(endpoint)

            self.assertEqual(
                response.status_code,
                401,
                f"{method} {endpoint} should require authentication"
            )

    def test_user_sees_only_their_own_items(self):
        self.create_item("User A Notebook", self.user_a_headers)
        self.create_item("User B Laptop", self.user_b_headers)

        response_a = self.client.get(
            "/items",
            headers=self.user_a_headers
        )

        response_b = self.client.get(
            "/items",
            headers=self.user_b_headers
        )

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)

        self.assertEqual(
            [item["name"] for item in response_a.json()],
            ["User A Notebook"]
        )

        self.assertEqual(
            [item["name"] for item in response_b.json()],
            ["User B Laptop"]
        )

    def test_user_cannot_read_another_users_item(self):
        item = self.create_item(
            "User A Notebook",
            self.user_a_headers
        )

        item_id = item.json()["id"]

        response = self.client.get(
            f"/items/{item_id}",
            headers=self.user_b_headers
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_update_another_users_item(self):
        item = self.create_item(
            "User A Notebook",
            self.user_a_headers
        )

        item_id = item.json()["id"]

        response = self.client.put(
            f"/items/{item_id}",
            json={"name": "Hacked Notebook"},
            headers=self.user_b_headers
        )

        self.assertEqual(response.status_code, 404)

        owner_response = self.client.get(
            f"/items/{item_id}",
            headers=self.user_a_headers
        )

        self.assertEqual(
            owner_response.json()["name"],
            "User A Notebook"
        )

    def test_user_cannot_delete_another_users_item(self):
        item = self.create_item(
            "User A Notebook",
            self.user_a_headers
        )

        item_id = item.json()["id"]

        response = self.client.delete(
            f"/items/{item_id}",
            headers=self.user_b_headers
        )

        self.assertEqual(response.status_code, 404)

        owner_response = self.client.get(
            f"/items/{item_id}",
            headers=self.user_a_headers
        )

        self.assertEqual(owner_response.status_code, 200)

    def test_user_cannot_assign_item_to_another_user(self):
        response = self.client.post(
            "/items",
            json={
                "name": "Notebook",
                "user_id": 2
            },
            headers=self.user_a_headers
        )

        self.assertEqual(response.status_code, 422)

        own_items = self.client.get(
            "/items",
            headers=self.user_a_headers
        )

        self.assertEqual(own_items.json(), [])


if __name__ == "__main__":
    unittest.main()
