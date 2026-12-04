"""Analytics summary: what the platform has done, counted from the real tables."""

import pytest

pytestmark = pytest.mark.filterwarnings("ignore:The HMAC key:UserWarning")

URL = "/api/v1/analytics/summary"


@pytest.fixture(autouse=True)
def _private_database(fresh_db):
    from app.services import workflow_service

    workflow_service.reset_checkpointer()
    yield
    workflow_service.reset_checkpointer()


def _ticket_id(client, headers, number):
    page = client.get("/api/v1/tickets", headers=headers, params={"search": number}).json()
    return next(t["id"] for t in page["items"] if t["ticket_number"] == number)


def test_it_requires_a_login(client):
    assert client.get(URL).status_code == 401


def test_a_viewer_can_read_the_summary_and_it_counts_every_ticket(client, viewer_headers):
    body = client.get(URL, headers=viewer_headers).json()

    assert body["tickets"]["total"] == 13
    assert sum(body["tickets"]["by_status"].values()) == body["tickets"]["total"]
    assert sum(body["tickets"]["by_channel"].values()) == body["tickets"]["total"]
    assert body["workflow"]["runs"] == 0
    assert body["workflow"]["avg_duration_seconds"] == 0
    assert body["approvals"]["refund_requests"] == 0


def test_runs_approvals_and_escalations_are_counted_after_workflows_ran(client, agent_headers):
    refund = _ticket_id(client, agent_headers, "CD-1002")
    breach = _ticket_id(client, agent_headers, "CD-1005")
    for ticket_id in (refund, breach):
        assert (
            client.post(f"/api/v1/tickets/{ticket_id}/run", headers=agent_headers).status_code
            == 202
        )

    body = client.get(URL, headers=agent_headers).json()

    assert body["workflow"]["runs"] == 2
    assert body["workflow"]["by_status"]["waiting_for_approval"] == 1
    assert body["workflow"]["by_status"]["escalated"] == 1
    assert body["approvals"]["by_status"]["pending"] == 1
    assert body["approvals"]["refund_requests"] == 1
    assert sum(body["escalations"]["by_team"].values()) == 1
    assert body["workflow"]["avg_duration_seconds"] >= 0


def test_cost_is_reported_with_how_many_runs_have_a_verified_price(client, agent_headers):
    ticket_id = _ticket_id(client, agent_headers, "CD-1010")
    client.post(f"/api/v1/tickets/{ticket_id}/run", headers=agent_headers)

    cost = client.get(URL, headers=agent_headers).json()["workflow"]["cost"]

    assert cost["total_tokens"] >= 0
    assert cost["runs_with_verified_price"] + cost["runs_without_verified_price"] == 1
    assert cost["usd"] >= 0
