import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

import main
from database.db import Base, get_db
from database.models import Tariff


@pytest.fixture()
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSession = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )
    Base.metadata.create_all(bind=test_engine)

    with TestingSession() as db:
        for tariff_data in main.DEFAULT_TARIFFS:
            tariff = db.get(Tariff, tariff_data["id"])

            if tariff is None:
                new_tariff = Tariff(
                    id=tariff_data["id"],
                    name=tariff_data["name"],
                    sessions=tariff_data["sessions"],
                    days=tariff_data["days"],
                    price=tariff_data["price"],
                )
                db.add(new_tariff)

        db.commit()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = override_get_db

    test_client = TestClient(main.app)

    try:
        yield test_client
    finally:
        test_client.close()
        main.app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()

