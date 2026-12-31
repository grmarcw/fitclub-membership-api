def register(client, phone="79990000001"):
    response = client.post("/clients", json={"name": "Анна", "phone": phone})
    assert response.status_code == 201
    return response.json()["id"]


def test_duplicate_phone_returns_409(client):
    register(client)
    response = client.post(
        "/clients",
        json={"name": "Другая Анна", "phone": "79990000001"},
    )
    assert response.status_code == 409


def test_visits_decrease_and_exhaustion_returns_400(client):
    client_id = register(client)
    purchase = client.post(
        f"/clients/{client_id}/memberships",
        json={"tariff_id": 1},
    )
    assert purchase.status_code == 201
    assert purchase.json()["visits_left"] == 1

    first_visit = client.post(f"/clients/{client_id}/visits")
    assert first_visit.status_code == 201
    assert first_visit.json()["visits_left"] == 0

    second_visit = client.post(f"/clients/{client_id}/visits")
    assert second_visit.status_code == 400
    assert second_visit.json()["detail"] == "нет действующего абонемента"


def test_unlimited_membership_does_not_decrease(client):
    client_id = register(client)
    purchase = client.post(
        f"/clients/{client_id}/memberships",
        json={"tariff_id": 3},
    )
    assert purchase.status_code == 201
    assert purchase.json()["visits_left"] is None

    for _ in range(3):
        response = client.post(f"/clients/{client_id}/visits")
        assert response.status_code == 201
        assert response.json()["visits_left"] is None


def test_cannot_buy_second_active_membership(client):
    client_id = register(client)
    first = client.post(
        f"/clients/{client_id}/memberships",
        json={"tariff_id": 2},
    )
    assert first.status_code == 201

    second = client.post(
        f"/clients/{client_id}/memberships",
        json={"tariff_id": 3},
    )
    assert second.status_code == 409
