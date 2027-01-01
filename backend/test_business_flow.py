"""Offline synthetic users only; verify ownership, conservation of reservations and points."""

from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
BASE = "/api/v1"

def actor():
    response = client.post(BASE + "/users/demo-session", json={"consent_synthetic": True})
    assert response.status_code == 200, response.text
    data = response.json()
    assert "email" not in data and "hostel" not in data and data["demo_only"] is True
    return data["id"], {"Authorization": "Bearer " + data["access_token"]}

def listing(user, category, name):
    uid, headers = user
    response = client.post(f"{BASE}/items/users/{uid}/items", headers=headers,
                           json={"name": name, "category": category, "condition":"good", "consent_synthetic": True})
    assert response.status_code == 200, response.text
    return response.json()["id"]

def intent(user, item, wants):
    uid, headers = user
    return client.post(f"{BASE}/barter/barter-intents?user_id={uid}", headers=headers,
                       json={"item_id":item, "want_category":wants})

def matches(user):
    uid, headers = user
    response = client.get(f"{BASE}/matches/{uid}", headers=headers)
    assert response.status_code == 200
    return response.json()

def credits(user):
    uid, headers = user
    return client.get(f"{BASE}/eco-credits/{uid}", headers=headers).json()

def items(user):
    uid, headers = user
    return client.get(f"{BASE}/items/users/{uid}/items", headers=headers).json()

def accept(user, match_id):
    uid, headers = user
    return client.post(f"{BASE}/matches/{match_id}/accept?user_id={uid}", headers=headers)

def test_no_real_registration_or_impersonation():
    assert client.post(BASE + "/users/", json={"name":"Not used","email":"invalid@example.test"}).status_code == 410
    assert client.post(BASE + "/users/demo-session", json={"consent_synthetic":False}).status_code == 422
    a, b = actor(), actor()
    b_item = listing(b, "electronics", "Synthetic calculator")
    assert client.get(f"{BASE}/items/users/{b[0]}/items").status_code == 401
    assert client.get(f"{BASE}/items/users/{b[0]}/items", headers=a[1]).status_code == 403
    assert client.get(f"{BASE}/items/{b_item}", headers=a[1]).status_code == 404
    assert client.post(f"{BASE}/items/users/{b[0]}/items",headers=a[1],json={"name":"Not owned","category":"textbook","condition":"good","consent_synthetic":True}).status_code == 403
    assert intent(a,b_item,"textbook").status_code == 404

def test_reciprocal_reservation_consent_and_idempotent_credits():
    a,b,c=actor(),actor(),actor()
    a_item=listing(a,"textbook","Demo textbook")
    b_item=listing(b,"lab equipment","Demo lab coat")
    c_item=listing(c,"textbook","Other fixture")
    assert not intent(a,a_item,"lab equipment").json()["match_found"]
    assert intent(a,a_item,"lab equipment").status_code==409
    found=intent(b,b_item,"textbook").json()
    assert found["match_found"]
    assert found["match"]["confidence"] is None
    mid=found["match"]["id"]
    assert matches(a)[0]["id"]==mid and matches(b)[0]["id"]==mid and matches(c)==[]
    assert items(a)[0]["status"]=="in_swap" and items(b)[0]["status"]=="in_swap"
    assert intent(b,b_item,"textbook").status_code==409
    assert not intent(c,c_item,"lab equipment").json()["match_found"]
    assert accept(c,mid).status_code==403
    assert accept(a,mid).json()["status"]=="pending"
    assert credits(a)==[] and credits(b)==[]
    # Two concurrent retries of the final consent: only one completion and credit set.
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:accept(b,mid), range(2)))
    assert all(r.status_code==200 and r.json()["status"]=="completed" for r in results)
    assert accept(a,mid).json()["status"]=="completed"
    assert len(credits(a))==len(credits(b))==1
    assert credits(a)[0]["amount"]==credits(b)[0]["amount"]==10
    for user in [a, b]:
        assert client.get(f"{BASE}/users/{user[0]}/stats", headers=user[1]).json()["total_swaps"] == 1
    board = client.get(BASE + "/eco-credits/leaderboard/top", headers=a[1]).json()
    assert sum(row["total_eco_credits"] for row in board if row["user_id"] in (a[0], b[0])) == 20
    assert all(row["demo_only"] and "email" not in row for row in board)
    assert items(a)[0]["status"]=="swapped" and items(b)[0]["status"]=="swapped"
    assert intent(a,a_item,"lab equipment").status_code==409

def test_exact_categories_and_distinct_three_way_cycle():
    a,b,c=actor(),actor(),actor()
    a_item=listing(a,"drafting tools","Synthetic drafter")
    b_item=listing(b,"clothing","Synthetic coat")
    c_item=listing(c,"stationery","Synthetic pencil set")
    assert not intent(a,a_item,"clothing").json()["match_found"]
    assert not intent(b,b_item,"stationery").json()["match_found"]
    r=intent(c,c_item,"drafting tools").json()
    assert r["match_found"] and r["match"]["type"]=="three_way"
    mid=r["match"]["id"]
    for user in [a,b,c]:
        assert matches(user)[0]["id"]==mid
    assert accept(a,mid).json()["status"]=="pending"
    assert accept(c,mid).json()["status"]=="pending"
    assert accept(b,mid).json()["status"]=="completed"
    assert all(len(credits(user))==1 for user in [a,b,c])

def test_lost_found_text_only_and_no_public_photo():
    a=actor()
    assert client.post(f"{BASE}/lost-found/?user_id={a[0]}", headers=a[1],
                       json={"item_name":"Demo umbrella","category":"accessories","type":"lost","consent_synthetic":True}).status_code==200
    assert client.post(BASE+"/lost-found/upload",headers=a[1]).status_code==410
    assert client.get(BASE+"/lost-found/",headers=a[1]).status_code==200
    assert client.get(BASE+"/lost-found/").status_code==401

def test_contact_text_rejected_without_echo_or_record():
    a=actor()
    payload={"name":"demo@example.com","category":"general","condition":"unknown","consent_synthetic":True}
    response=client.post(f"{BASE}/items/users/{a[0]}/items",headers=a[1],json=payload)
    assert response.status_code==422
    assert "demo@example.com" not in response.text
    assert items(a)==[]
