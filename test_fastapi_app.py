
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base
from fastapi_app import create_app


class TestItemCRUD(unittest.TestCase):

    def setUp(self):
        # Create a separate in-memory database for this test
        self.test_engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )

        # Create database tables
        Base.metadata.create_all(bind=self.test_engine)

        # Create a session factory connected to the test database
        TestingSessionLocal = sessionmaker(
            bind=self.test_engine,
            autoflush=False,
            autocommit=False
        )

        # Inject the test database into the application
        self.app = create_app(session_factory=TestingSessionLocal)
        self.client = TestClient(self.app)

    def tearDown(self):
        # Close the client and dispose of the test database
        self.client.close()
        self.test_engine.dispose()

    def test_create_item_returns_created_item(self):
        response = self.client.post(
            "/items",
            json={"name": "Notebook", "description": "Grid paper"},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {"id": 1, "name": "Notebook", "description": "Grid paper"},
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
                {"id": 2, "name": "Pen", "description": None},
            ],
        )

    def test_get_item_returns_item_by_id(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.get("/items/1")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"id": 1, "name": "Notebook", "description": None},
        )

    def test_update_item_replaces_existing_item(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.put(
            "/items/1",
            json={"name": "Journal", "description": "Lined paper"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"id": 1, "name": "Journal", "description": "Lined paper"},
        )
        self.assertEqual(
            self.client.get("/items/1").json(),
            {"id": 1, "name": "Journal", "description": "Lined paper"},
        )

    def test_update_rejects_invalid_name_without_changing_item(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.put("/items/1", json={"name": "   "})

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            self.client.get("/items/1").json(),
            {"id": 1, "name": "Notebook", "description": None},
        )

    def test_delete_item_returns_no_content_and_removes_item(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.delete("/items/1")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get("/items").json(), [])
        self.assertEqual(self.client.get("/items/1").status_code, 404)

    def test_create_item_rejects_whitespace_only_name(self):
        response = self.client.post("/items", json={"name": "   "})

        self.assertEqual(response.status_code, 422)

    def test_create_item_rejects_unrecognized_fields(self):
        response = self.client.post(
            "/items",
            json={"name": "Notebook", "descripton": "Misspelled field"},
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/items").json(), [])

    def test_update_item_rejects_unrecognized_fields_without_changing_item(self):
        self.client.post("/items", json={"name": "Notebook"})

        response = self.client.put(
            "/items/1",
            json={"name": "Journal", "descripton": "Misspelled field"},
        )

        self.assertEqual(response.status_code, 422)
        self.assertEqual(
            self.client.get("/items/1").json(),
            {"id": 1, "name": "Notebook", "description": None},
        )

    def test_missing_item_returns_not_found_for_read_update_and_delete(self):
        response = self.client.get("/items/99")
        self.assertEqual(response.status_code, 404)

        response = self.client.put("/items/99", json={"name": "Notebook"})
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


if __name__ == "__main__":
    unittest.main()
