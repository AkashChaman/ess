"""Seed 1,000 fake employees for ADM-02 performance testing.

Usage:
    cd backend
    source .venv/bin/activate
    python scripts/seed_employees.py [--count 1000] [--clean]

Options:
    --count N   Number of fake employees to insert (default: 1000)
    --clean     Delete all seeded employees (employee_code LIKE 'SEED-%') first
"""
import argparse
import asyncio
import random
import sys
import uuid

from faker import Faker
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, ".")

from app.core.config import settings
from app.core.ids import generate_id
from app.core.security import hash_password
from app.models.employee import Employee
from app.models.enums import EmployeeStatus, Role

fake = Faker()
random.seed(42)

DESIGNATIONS = [
    "Software Engineer", "Senior Software Engineer", "Engineering Manager",
    "Product Manager", "Designer", "Data Analyst", "HR Specialist",
    "Finance Analyst", "Operations Manager", "QA Engineer",
]


async def run(count: int, clean: bool) -> None:
    engine = create_async_engine(settings.database_url, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        if clean:
            await session.execute(
                text("DELETE FROM employees WHERE employee_code LIKE 'SEED-%'")
            )
            await session.commit()
            print("Cleaned up seeded employees.")

        batch: list[Employee] = []
        inserted = 0

        for _ in range(count):
            # UUID-suffixed emails are guaranteed unique across runs.
            email = f"seed_{uuid.uuid4().hex}@example.com"
            emp = Employee(
                id=generate_id("emp"),
                employee_code=f"SEED-{generate_id('ec')}",
                name=fake.name(),
                email=email,
                password_hash=hash_password("Seeded1!"),
                role=Role.EMPLOYEE,
                designation=random.choice(DESIGNATIONS),
                status=random.choices(
                    [EmployeeStatus.ACTIVE, EmployeeStatus.DEACTIVATED],
                    weights=[90, 10],
                )[0],
                must_change_password=False,
            )
            batch.append(emp)
            inserted += 1

            if len(batch) >= 100:
                session.add_all(batch)
                await session.commit()
                print(f"  Inserted {inserted}/{count}…")
                batch = []

        if batch:
            session.add_all(batch)
            await session.commit()
            print(f"  Inserted {inserted}/{count}…")

    await engine.dispose()
    print(f"Done. Inserted {inserted} employees.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--clean", action="store_true")
    args = parser.parse_args()
    asyncio.run(run(args.count, args.clean))
