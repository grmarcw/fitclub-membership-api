from datetime import date, timedelta

from fastapi import FastAPI, Depends, status, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload, Session

from database.db import Session as dbSession, get_db
from database.init_db import create_tables
from database.models import Tariff, Membership, Client, Visit
from pydantic_schemas import (
    TariffOut,
    ClientOut,
    ClientCreate,
    ClientDetail,
    MembershipOut,
    MembershipCreate,
    VisitCreated,
    VisitOut,
)

from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    seed_tariffs()
    yield


app = FastAPI(
    title="FitClub membership API",
    lifespan=lifespan,
)

DEFAULT_TARIFFS = [
    {
        "id": 1,
        "name": "разовое",
        "sessions": 1,
        "days": 7,
        "price": 1000,
    },
    {
        "id": 2,
        "name": "8 занятий",
        "sessions": 8,
        "days": 30,
        "price": 6000,
    },
    {
        "id": 3,
        "name": "безлимит",
        "sessions": None,
        "days": 30,
        "price": 9000,
    },
]


def seed_tariffs():
    with dbSession() as db:
        for tariff_data in DEFAULT_TARIFFS:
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


def get_active_membership(db: Session, client_id: int):
    today = date.today()

    memberships = db.scalars(
        select(Membership)
        .options(joinedload(Membership.tariff))
        .where(Membership.client_id == client_id)
        .order_by(
            Membership.purchased_at.desc(),
            Membership.id.desc(),
        )
    ).all()

    for membership in memberships:
        if membership.expires_at >= today and (
            membership.visits_left is None or membership.visits_left > 0
        ):
            return membership

    return None


@app.get("/plans", response_model=list[TariffOut])
def get_plans(db: Session = Depends(get_db)):
    return db.scalars(select(Tariff).order_by(Tariff.id)).all()


@app.post(
    "/clients",
    response_model=ClientOut,
    status_code=status.HTTP_201_CREATED,
)
def create_client(
    payload: ClientCreate,
    db: Session = Depends(get_db),
):
    name = payload.name.strip()
    phone = payload.phone.strip()

    if not name or not phone:
        raise HTTPException(
            status_code=422,
            detail="имя и телефон не могут быть пустыми",
        )

    client = Client(
        name=name,
        phone=phone,
    )

    db.add(client)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="клиент с таким телефоном уже существует",
        )

    db.refresh(client)
    return client


@app.get(
    "/clients/{client_id}",
    response_model=ClientDetail,
)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
):
    client = db.get(Client, client_id)

    if client is None:
        raise HTTPException(
            status_code=404,
            detail="клиент не найден",
        )

    membership = get_active_membership(db, client_id)

    return {
        "id": client.id,
        "name": client.name,
        "phone": client.phone,
        "active_membership": membership,
    }


@app.post(
    "/clients/{client_id}/memberships",
    response_model=MembershipOut,
    status_code=status.HTTP_201_CREATED,
)
def buy_membership(
    client_id: int,
    payload: MembershipCreate,
    db: Session = Depends(get_db),
):
    client = db.get(Client, client_id)

    if client is None:
        raise HTTPException(
            status_code=404,
            detail="клиент не найден",
        )

    tariff = db.get(Tariff, payload.tariff_id)

    if tariff is None:
        raise HTTPException(
            status_code=404,
            detail="тариф не найден",
        )

    if get_active_membership(db, client_id) is not None:
        raise HTTPException(
            status_code=409,
            detail="у клиента уже есть активный абонемент",
        )

    today = date.today()

    membership = Membership(
        client_id=client_id,
        tariff_id=tariff.id,
        purchased_at=today,
        expires_at=today + timedelta(days=tariff.days),
        visits_left=tariff.sessions,
    )

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return db.scalar(
        select(Membership)
        .options(joinedload(Membership.tariff))
        .where(Membership.id == membership.id)
    )


@app.post(
    "/clients/{client_id}/visits",
    response_model=VisitCreated,
    status_code=status.HTTP_201_CREATED,
)
def create_visit(
    client_id: int,
    db: Session = Depends(get_db),
):
    client = db.get(Client, client_id)

    if client is None:
        raise HTTPException(
            status_code=404,
            detail="клиент не найден",
        )

    membership = get_active_membership(db, client_id)

    if membership is None:
        raise HTTPException(
            status_code=400,
            detail="нет действующего абонемента",
        )

    if membership.visits_left is not None:
        membership.visits_left -= 1

    visit = Visit(
        client_id=client_id,
        membership_id=membership.id,
        visited_at=date.today(),
    )

    db.add(visit)
    db.commit()
    db.refresh(visit)
    db.refresh(membership)

    return VisitCreated(
        visit_id=visit.id,
        visited_at=visit.visited_at,
        visits_left=membership.visits_left,
    )


@app.get(
    "/clients/{client_id}/visits",
    response_model=list[VisitOut],
)
def get_visits(
    client_id: int,
    db: Session = Depends(get_db),
):
    client = db.get(Client, client_id)

    if client is None:
        raise HTTPException(
            status_code=404,
            detail="клиент не найден",
        )

    return db.scalars(
        select(Visit)
        .where(Visit.client_id == client_id)
        .order_by(
            Visit.visited_at.desc(),
            Visit.id.desc(),
        )
    ).all()


@app.get(
    "/clients",
    response_model=list[ClientOut],
)
def get_clients(
    phone: str | None = Query(default=None, min_length=1),
    db: Session = Depends(get_db),
):
    query = select(Client).order_by(Client.id)

    if phone is not None:
        phone = phone.strip()
        query = query.where(Client.phone == phone)

    return db.scalars(query).all()
