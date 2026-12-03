from fastapi.testclient import TestClient
import pytest
from backend.main import app
from backend.state_machine import State,move
client=TestClient(app)
def test_fixture_session():
    response=client.post('/sessions'); assert response.status_code==201
    body=response.json(); assert body['mode']=='fixture'
    sid=body['id']; assert client.get(f'/sessions/{sid}/spec').json()==body['spec']
    msg=client.post(f'/sessions/{sid}/messages',json={'text':'ابي زر اصغر'})
    assert msg.json()['route']=='fixture'
def test_unknown_session(): assert client.get('/sessions/missing/spec').status_code==404
def test_illegal_transition():
    with pytest.raises(ValueError): move(State.SUBMITTED,State.EDITING)
def test_withdrawal_allowed_before_review(): assert move(State.SUBMITTED,State.WITHDRAWN)==State.WITHDRAWN
