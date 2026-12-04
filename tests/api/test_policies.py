"""The tools-and-policies view: each tool the policy knows, its risk, and whether it can run."""

import pytest

pytestmark = pytest.mark.filterwarnings("ignore:The HMAC key:UserWarning")

URL = "/api/v1/policies"


def test_it_requires_a_login(client):
    assert client.get(URL).status_code == 401


def test_a_viewer_sees_every_policy_row_with_risk_and_approval(client, viewer_headers):
    rows = {r["name"]: r for r in client.get(URL, headers=viewer_headers).json()["tools"]}

    assert rows["get_customer"] == {
        "name": "get_customer",
        "description": rows["get_customer"]["description"],
        "risk": "low",
        "requires_approval": False,
        "prohibited": False,
        "registered": True,
    }
    assert rows["create_refund_request"]["requires_approval"] is True
    assert rows["create_refund_request"]["risk"] == "high"
    assert rows["create_refund_request"]["description"]


def test_prohibited_tools_are_listed_as_refused_and_not_registered(client, viewer_headers):
    rows = {r["name"]: r for r in client.get(URL, headers=viewer_headers).json()["tools"]}

    for name in ("close_account", "delete_workspace"):
        assert rows[name]["prohibited"] is True
        assert rows[name]["risk"] == "prohibited"
        assert rows[name]["registered"] is False


def test_the_view_also_states_the_refund_limits(client, viewer_headers):
    limits = client.get(URL, headers=viewer_headers).json()["limits"]

    assert limits["refunds_require_approval"] is True
    assert limits["max_refund_without_approval"] == 0
    assert limits["approval_timeout_minutes"] == 1440
