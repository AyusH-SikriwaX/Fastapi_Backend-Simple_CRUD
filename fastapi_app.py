
from fastapi import FastAPI, HTTPException, Response, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import Base, engine, SessionLocal
from models import ItemDB


# Create database tables if they do not already exist
Base.metadata.create_all(bind=engine)


# Request model: data accepted from the client
class ItemInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: str | None = None

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


# Response model: data returned to the client
class Item(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None = None


def create_app(session_factory=SessionLocal) -> FastAPI:
    app = FastAPI(title="Item CRUD API")

    # Create and close a database session for each request
    def get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    # CREATE
    @app.post("/items", response_model=Item, status_code=201)
    def create_item(
        item_input: ItemInput,
        db: Session = Depends(get_db)
    ):
        item = ItemDB(**item_input.model_dump())

        db.add(item)
        db.commit()
        db.refresh(item)

        return item

    # READ ALL
    @app.get("/items", response_model=list[Item])
    def list_items(db: Session = Depends(get_db)):
        return db.scalars(select(ItemDB)).all()

    # READ ONE
    @app.get("/items/{item_id}", response_model=Item)
    def get_item(item_id: int, db: Session = Depends(get_db)):
        item = db.get(ItemDB, item_id)

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Item not found"
            )

        return item

    # UPDATE
    @app.put("/items/{item_id}", response_model=Item)
    def update_item(
        item_id: int,
        item_input: ItemInput,
        db: Session = Depends(get_db)
    ):
        item = db.get(ItemDB, item_id)

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Item not found"
            )

        item.name = item_input.name
        item.description = item_input.description

        db.commit()
        db.refresh(item)

        return item

    # DELETE
    @app.delete("/items/{item_id}", status_code=204)
    def delete_item(item_id: int, db: Session = Depends(get_db)):
        item = db.get(ItemDB, item_id)

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Item not found"
            )

        db.delete(item)
        db.commit()

        return Response(status_code=204)

    return app


app = create_app()
