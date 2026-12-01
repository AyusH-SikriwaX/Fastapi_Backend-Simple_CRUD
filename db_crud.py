
from sqlalchemy import select
from database import SessionLocal
from models import ItemDB


# Open a database session
with SessionLocal() as db:

    # -------------------------
    # 1. CREATE
    # -------------------------

    new_item = ItemDB(
        name="CRUD Demo Notebook",
        description="Created using SQLAlchemy"
    )

    db.add(new_item)
    db.commit()
    db.refresh(new_item)

    print("CREATED:", new_item.id, new_item.name)


    # -------------------------
    # 2. READ
    # -------------------------

    item = db.scalar(
        select(ItemDB).where(ItemDB.id == new_item.id)
    )

    print("READ:", item.id, item.name)


    # -------------------------
    # 3. UPDATE
    # -------------------------

    item.name = "Updated Notebook"

    db.commit()
    db.refresh(item)

    print("UPDATED:", item.id, item.name)


    # -------------------------
    # 4. DELETE
    # -------------------------

    db.delete(item)
    db.commit()

    print("DELETED:", new_item.id)
