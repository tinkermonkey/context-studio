"""An undeclared query parameter is refused with a 422 on every endpoint (#2027)."""

from fastapi import Depends, FastAPI, Query
from fastapi.testclient import TestClient

from adapters.web.query_params import refuse_unknown_query_params


def paging(limit: int = Query(10), offset: int = Query(0)) -> tuple[int, int]:
    return limit, offset


def make_client() -> TestClient:
    app = FastAPI(dependencies=[Depends(refuse_unknown_query_params)])

    @app.get("/things/{thing_id}")
    def things(
        thing_id: str, status: str | None = Query(None, alias="state"), page=Depends(paging)
    ):
        return {"id": thing_id}

    @app.get("/bare")
    def bare():
        return {}

    return TestClient(app)


def test_declared_parameters_pass_by_alias_and_through_dependencies():
    client = make_client()

    assert (
        client.get("/things/1", params={"state": "x", "limit": 5, "offset": 1}).status_code == 200
    )
    assert client.get("/things/1").status_code == 200


def test_the_python_name_of_an_aliased_parameter_is_refused():
    response = make_client().get("/things/1", params={"status": "x"})

    assert response.status_code == 422
    assert "accepts: limit, offset, state" in response.json()["detail"][0]["msg"]


def test_an_endpoint_with_no_parameters_says_so():
    response = make_client().get("/bare", params={"x": 1})

    assert response.status_code == 422
    assert "accepts: none" in response.json()["detail"][0]["msg"]


def test_the_app_refuses_unknown_parameters_on_all_its_routes():
    import app as context_studio

    assert any(
        d.dependency is refuse_unknown_query_params for d in context_studio.app.router.dependencies
    )
