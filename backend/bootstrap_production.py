"""Run once after applying Alembic migrations to a new production database.

This intentionally does not run during FastAPI startup because Vercel may start
many function instances concurrently.
"""

from app import models
from app.config import settings
from app.database import SessionLocal
from app.security import hash_password


def main() -> None:
    db = SessionLocal()
    try:
        ground_floor = db.query(models.Floor).filter(
            models.Floor.name.ilike("Ground Floor"),
            models.Floor.is_active.is_(True),
        ).first()

        if ground_floor:
            dining_tables = db.query(models.DiningTable).filter(
                models.DiningTable.floor_id == ground_floor.id
            ).all()
            existing_names = set()

            for dining_table in dining_tables:
                normalized_name = dining_table.name.strip().casefold()
                existing_names.add(normalized_name)
                if normalized_name in {"g8", "g8 table"}:
                    dining_table.is_active = True

            next_order = max(
                (table.sort_order or 0 for table in dining_tables),
                default=0,
            ) + 1
            for table_name in ("Staff Table 1", "Staff Table 2"):
                if table_name.casefold() not in existing_names:
                    db.add(
                        models.DiningTable(
                            floor_id=ground_floor.id,
                            name=table_name,
                            capacity=4,
                            sort_order=next_order,
                            is_active=True,
                        )
                    )
                    next_order += 1

        if settings.INITIAL_ADMIN_PASSWORD:
            if db.query(models.User).count() == 0:
                db.add(
                    models.User(
                        username=settings.INITIAL_ADMIN_USERNAME,
                        full_name=settings.INITIAL_ADMIN_FULL_NAME,
                        password_hash=hash_password(settings.INITIAL_ADMIN_PASSWORD),
                        role=models.RoleName.admin,
                        is_active=True,
                        must_change_password=False,
                    )
                )

        db.commit()
        print("Royal Skye one-time database bootstrap completed.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
