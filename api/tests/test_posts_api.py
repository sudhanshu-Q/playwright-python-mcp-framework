import json
from pathlib import Path

import pytest

@pytest.mark.sanity
@pytest.mark.smoke
@pytest.mark.regression
@pytest.mark.api
def test_get_post(api_client):
    response = api_client.get("/posts/1")

    api_client.validate_status(response, 200)
    body = response.json()
    assert body["id"] == 1
    assert body["title"]

@pytest.mark.sanity
@pytest.mark.api
def test_create_post(api_client):
    payload_path = Path(__file__).parents[1] / "data" / "post_payload.json"
    payload = json.loads(payload_path.read_text(encoding="utf-8"))

    response = api_client.post("/posts", payload)

    api_client.validate_status(response, 201)
    body = response.json()
    assert body["title"] == payload["title"]
    assert body["body"] == payload["body"]
