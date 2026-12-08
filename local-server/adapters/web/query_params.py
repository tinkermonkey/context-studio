"""
Refuse a query parameter an endpoint does not declare.

FastAPI ignores undeclared query parameters, so a misspelt filter (`proposal_status=open`
for `status`) is dropped without a word and the call answers as if it had no filter
(#2027). `refuse_unknown_query_params` is an app-level dependency: it compares each
request's query keys with the ones the matched route declares, directly or through its
dependencies, and answers 422 naming the unknown ones and the accepted ones.
"""

from fastapi import HTTPException, Request, status
from fastapi.dependencies.models import Dependant


def _declared(dependant: Dependant) -> set[str]:
    """The query parameter names a route and its dependencies declare."""
    names = {p.alias for p in dependant.query_params}
    for dependency in dependant.dependencies:
        names |= _declared(dependency)
    return names


def refuse_unknown_query_params(request: Request) -> None:
    """Raise 422 when the request carries a query parameter its route does not declare."""
    route = request.scope.get("route")
    dependant = getattr(route, "dependant", None)
    if dependant is None:
        return
    accepted = sorted(_declared(dependant))
    unknown = sorted(set(request.query_params) - set(accepted))
    if not unknown:
        return
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=[
            {
                "type": "extra_forbidden",
                "loc": ["query", name],
                "msg": (
                    f"Unknown query parameter '{name}'; this endpoint accepts: "
                    f"{', '.join(accepted) or 'none'}"
                ),
                "input": request.query_params[name],
            }
            for name in unknown
        ],
    )
