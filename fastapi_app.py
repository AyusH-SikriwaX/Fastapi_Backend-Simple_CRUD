
from fastapi import FastAPI, HTTPException, Response, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator
)

from sqlalchemy import select
from sqlalchemy.orm import Session

import jwt

from database import Base, engine, SessionLocal
from models import ItemDB, UserDB

from auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


# Create database tables if they do not already exist
Base.metadata.create_all(bind=engine)


# --------------------------------------------------
# PYDANTIC MODELS
# --------------------------------------------------

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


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


bearer_scheme = HTTPBearer(auto_error=False)


# --------------------------------------------------
# APPLICATION FACTORY
# --------------------------------------------------

def create_app(session_factory=SessionLocal) -> FastAPI:

    app = FastAPI(title="Item CRUD API")

    # Create and close a database session for each request
    def get_db():
        db = session_factory()

        try:
            yield db
        finally:
            db.close()

    # --------------------------------------------------
    # REGISTRATION
    # --------------------------------------------------

    @app.post(
        "/auth/register",
        response_model=UserPublic,
        status_code=201
    )
    def register_user(
        user_input: UserCreate,
        db: Session = Depends(get_db)
    ):

        # Check whether the email is already registered
        existing_user = db.scalar(
            select(UserDB).where(
                UserDB.email == str(user_input.email)
            )
        )

        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        # Hash the password before storing it
        user = UserDB(
            email=str(user_input.email),
            hashed_password=hash_password(user_input.password)
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return user

    # --------------------------------------------------
    # LOGIN
    # --------------------------------------------------

    @app.post(
        "/auth/login",
        response_model=TokenResponse
    )
    def login_user(
        credentials: UserLogin,
        db: Session = Depends(get_db)
    ):

        # Find the user by email
        user = db.scalar(
            select(UserDB).where(
                UserDB.email == str(credentials.email)
            )
        )

        # Verify user and password
        if (
            user is None
            or not verify_password(
                credentials.password,
                user.hashed_password
            )
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"}
            )

        # Generate JWT
        access_token = create_access_token(user.id)

        return TokenResponse(access_token=access_token)

    # --------------------------------------------------
    # AUTHENTICATION DEPENDENCY
    # --------------------------------------------------

    def get_current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(
            bearer_scheme
        ),
        db: Session = Depends(get_db)
    ):

        if credentials is None:
            raise HTTPException(
                status_code=401,
                detail="Authentication required",
                headers={"WWW-Authenticate": "Bearer"}
            )

        try:
            payload = decode_access_token(credentials.credentials)
            user_id = int(payload["sub"])

        except (
            jwt.InvalidTokenError,
            KeyError,
            TypeError,
            ValueError
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"}
            )

        user = db.get(UserDB, user_id)

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"}
            )

        return user

    # --------------------------------------------------
    # CURRENT USER PROFILE
    # --------------------------------------------------

    @app.get("/users/me", response_model=UserPublic)
    def get_my_profile(
        current_user: UserDB = Depends(get_current_user)
    ):
        return current_user

    # --------------------------------------------------
    # CREATE ITEM
    # --------------------------------------------------

    @app.post(
        "/items",
        response_model=Item,
        status_code=201
    )
    def create_item(
        item_input: ItemInput,
        db: Session = Depends(get_db),
        current_user: UserDB = Depends(get_current_user)
    ):

        # Associate the new item with the logged-in user
        item = ItemDB(
            **item_input.model_dump(),
            user_id=current_user.id
        )

        db.add(item)
        db.commit()
        db.refresh(item)

        return item

    # --------------------------------------------------
    # READ ALL ITEMS
    # --------------------------------------------------

    @app.get("/items", response_model=list[Item])
    def list_items(
        db: Session = Depends(get_db),
        current_user: UserDB = Depends(get_current_user)
    ):

        # Retrieve only items owned by the current user
        items = db.scalars(
            select(ItemDB).where(
                ItemDB.user_id == current_user.id
            )
        ).all()

        return items

    # --------------------------------------------------
    # READ ONE ITEM
    # --------------------------------------------------

    @app.get("/items/{item_id}", response_model=Item)
    def get_item(
        item_id: int,
        db: Session = Depends(get_db),
        current_user: UserDB = Depends(get_current_user)
    ):

        # Find the item only if it belongs to the current user
        item = db.scalar(
            select(ItemDB).where(
                ItemDB.id == item_id,
                ItemDB.user_id == current_user.id
            )
        )

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Item not found"
            )

        return item

    # --------------------------------------------------
    # UPDATE ITEM
    # --------------------------------------------------

    @app.put("/items/{item_id}", response_model=Item)
    def update_item(
        item_id: int,
        item_input: ItemInput,
        db: Session = Depends(get_db),
        current_user: UserDB = Depends(get_current_user)
    ):

        # Find the item only if it belongs to the current user
        item = db.scalar(
            select(ItemDB).where(
                ItemDB.id == item_id,
                ItemDB.user_id == current_user.id
            )
        )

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

    # --------------------------------------------------
    # DELETE ITEM
    # --------------------------------------------------

    @app.delete("/items/{item_id}", status_code=204)
    def delete_item(
        item_id: int,
        db: Session = Depends(get_db),
        current_user: UserDB = Depends(get_current_user)
    ):

        # Find the item only if it belongs to the current user
        item = db.scalar(
            select(ItemDB).where(
                ItemDB.id == item_id,
                ItemDB.user_id == current_user.id
            )
        )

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
