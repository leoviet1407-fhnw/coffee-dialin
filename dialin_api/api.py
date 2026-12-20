"""HTTP interface: routes, status codes and headers.

Handlers stay thin: FastAPI has already validated the input against the
schemas; the handler calls the service and shapes the HTTP response.

Security (lecture 08 / 08A), checked before any handler runs:
  identity    CurrentUser reads "Authorization: Bearer <JWT>"     -> 401 if missing or invalid
  permission  ProductAdmin requires the products:write permission -> 403 for ordinary users
  ownership   every coffee query is limited to the user (service) -> 404 for someone else's
Public: GET /products, POST /auth/register, POST /auth/token.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .accounts import AccountService, Unauthorized, require_permission
from .schemas import (
    BrewCreate, Brew, Coffee, CoffeeCreate, CoffeeUpdate, Credentials, ErrorMessage, Method, Product,
    ProductCreate, ProductInput, Recipe, RecipeSave, RecordId, Token, User,
)
from .service import DialInService


def get_service(request: Request) -> DialInService:
    return request.app.state.service


def get_accounts(request: Request) -> AccountService:
    return request.app.state.accounts


Service = Annotated[DialInService, Depends(get_service)]
Accounts = Annotated[AccountService, Depends(get_accounts)]

# auto_error=False: we answer a missing token ourselves with 401 and a clear message.
bearer = HTTPBearer(auto_error=False, description="The access_token from POST /api/auth/token.")
BearerToken = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def get_current_user(credentials: BearerToken, accounts: Accounts) -> dict:
    if credentials is None:
        raise Unauthorized("Please log in.")
    return accounts.principal(credentials.credentials)


CurrentUser = Annotated[dict, Depends(get_current_user)]


def can_manage_products(user: CurrentUser) -> dict:
    """A verified user is not automatically an admin (08A A10): denied means the service is not called."""
    return require_permission(user, "products:write")


ProductAdmin = Annotated[dict, Depends(can_manage_products)]

NOT_FOUND = {404: {"model": ErrorMessage, "description": "No record with this ID for this user."}}
INVALID = {422: {"description": "Invalid input, or valid input that breaks a business rule."}}
CONFLICT = {409: {"model": ErrorMessage, "description": "Not enough coffee left for this dose."}}
UNAUTHORIZED = {401: {"model": ErrorMessage, "description": "Missing, wrong or expired login token."}}
FORBIDDEN = {403: {"model": ErrorMessage, "description": "Logged in, but this account may not do this."}}

router = APIRouter(prefix="/api")


# ---- accounts ----------------------------------------------------------------------------


@router.post("/auth/register", response_model=User, status_code=201, tags=["accounts"],
             summary="Create an account (always with the user role)",
             responses={409: {"model": ErrorMessage, "description": "Email already registered."}, **INVALID})
def register(body: Credentials, accounts: Accounts):
    return accounts.register(body.email, body.password)


@router.post("/auth/token", response_model=Token, responses=UNAUTHORIZED, tags=["accounts"],
             summary="Log in: verify the password and issue a signed JWT")
def issue_token(body: Credentials, accounts: Accounts):
    return accounts.login(body.email, body.password)


@router.get("/auth/me", response_model=User, responses=UNAUTHORIZED, tags=["accounts"],
            summary="Who am I, and which permissions do I have?")
def me(user: CurrentUser):
    return user


# ---- products: everyone may read; only an admin may change the PHIN catalogue -------------


@router.get("/products", response_model=list[Product], tags=["products"])
def list_products(service: Service):
    return service.list_products()


@router.post("/products", response_model=Product, status_code=201, tags=["products"],
             responses={**UNAUTHORIZED, **FORBIDDEN, **INVALID,
                        409: {"model": ErrorMessage, "description": "A product with this id exists."}},
             summary="Admin only: add a coffee to the PHIN catalogue")
def create_product(body: ProductCreate, response: Response, admin: ProductAdmin, service: Service):
    product = service.create_product(body.model_dump())
    response.headers["Location"] = f"/api/products/{product.id}"
    return product


@router.put("/products/{product_id}", response_model=Product, tags=["products"],
            responses={**UNAUTHORIZED, **FORBIDDEN, **INVALID,
                       404: {"model": ErrorMessage, "description": "No product with this id."}},
            summary="Admin only: change a coffee in the PHIN catalogue")
def update_product(product_id: str, body: ProductInput, admin: ProductAdmin, service: Service):
    return service.update_product(product_id, body.model_dump())


# ---- coffees -------------------------------------------------------------------


@router.get("/coffees", response_model=list[Coffee], responses=UNAUTHORIZED, tags=["coffees"])
def list_coffees(user: CurrentUser, service: Service):
    return service.list_coffees(user["id"])


@router.post("/coffees", response_model=Coffee, status_code=201, responses={**UNAUTHORIZED, **INVALID},
             tags=["coffees"])
def create_coffee(body: CoffeeCreate, response: Response, user: CurrentUser, service: Service):
    coffee = service.create_coffee(user["id"], body.model_dump())
    response.headers["Location"] = f"/api/coffees/{coffee['id']}"
    return coffee


@router.get("/coffees/{coffee_id}", response_model=Coffee, responses={**UNAUTHORIZED, **NOT_FOUND},
            tags=["coffees"])
def read_coffee(coffee_id: RecordId, user: CurrentUser, service: Service):
    return service.get_coffee(user["id"], coffee_id)


@router.put("/coffees/{coffee_id}", response_model=Coffee, responses={**UNAUTHORIZED, **NOT_FOUND, **INVALID},
            tags=["coffees"])
def update_coffee(coffee_id: RecordId, body: CoffeeUpdate, user: CurrentUser, service: Service):
    return service.update_coffee(user["id"], coffee_id, body.model_dump())


@router.delete("/coffees/{coffee_id}", status_code=204, responses={**UNAUTHORIZED, **NOT_FOUND}, tags=["coffees"])
def delete_coffee(coffee_id: RecordId, user: CurrentUser, service: Service):
    service.delete_coffee(user["id"], coffee_id)
    return Response(status_code=204)


# ---- brews -----------------------------------------------------------------------


@router.get("/coffees/{coffee_id}/brews", response_model=list[Brew], responses={**UNAUTHORIZED, **NOT_FOUND},
            tags=["brews"])
def list_brews(coffee_id: RecordId, user: CurrentUser, service: Service, method: Method | None = None):
    return service.list_brews(user["id"], coffee_id, method.value if method else None)


@router.post(
    "/coffees/{coffee_id}/brews",
    response_model=Brew,
    status_code=201,
    responses={**UNAUTHORIZED, **NOT_FOUND, **CONFLICT, **INVALID},
    tags=["brews"],
    summary="Log a brew, subtract its dose from stock, get advice for the next one",
)
def add_brew(coffee_id: RecordId, body: BrewCreate, response: Response, user: CurrentUser, service: Service):
    brew = service.add_brew(user["id"], coffee_id, body.model_dump())
    response.headers["Location"] = f"/api/brews/{brew['id']}"
    return brew


@router.get("/brews/{brew_id}", response_model=Brew, responses={**UNAUTHORIZED, **NOT_FOUND}, tags=["brews"])
def read_brew(brew_id: RecordId, user: CurrentUser, service: Service):
    return service.get_brew(user["id"], brew_id)


@router.delete("/brews/{brew_id}", status_code=204, responses={**UNAUTHORIZED, **NOT_FOUND}, tags=["brews"],
               summary="Delete a brew and return its dose to stock")
def delete_brew(brew_id: RecordId, user: CurrentUser, service: Service):
    service.delete_brew(user["id"], brew_id)
    return Response(status_code=204)


# ---- recipes ---------------------------------------------------------------------


@router.get("/coffees/{coffee_id}/recipes", response_model=list[Recipe], responses={**UNAUTHORIZED, **NOT_FOUND},
            tags=["recipes"])
def list_recipes(coffee_id: RecordId, user: CurrentUser, service: Service):
    return service.list_recipes(user["id"], coffee_id)


@router.put(
    "/coffees/{coffee_id}/recipes/{method}",
    response_model=Recipe,
    responses={**UNAUTHORIZED, **NOT_FOUND, **INVALID},
    tags=["recipes"],
    summary="Save a balanced brew as the recipe for this method (replaces the old one)",
)
def save_recipe(coffee_id: RecordId, method: Method, body: RecipeSave, user: CurrentUser, service: Service):
    return service.save_recipe(user["id"], coffee_id, method.value, body.brew_id)
