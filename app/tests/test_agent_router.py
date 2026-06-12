from app.agent.router import route_workflow


def test_router_routes_light_requests_to_wiz():
    assert route_workflow("Please Turn bedroom light to white") == "wiz"
    assert route_workflow("Set bedroom brightness to 40 percent") == "wiz"


def test_router_routes_interview_updates_to_interview():
    assert route_workflow("HR from Acme said my round 3 is completed") == "interview"
