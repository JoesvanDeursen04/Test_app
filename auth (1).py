"""
POST /auth/register, POST /auth/login, GET /auth/me
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_manager
from app.models import Manager
from app.schemas import GamificationOut, ManagerCreate, ManagerOut, Token
from app.security import create_access_token, hash_password, verify_password
from app.services.gamification import gamification_stats

router = APIRouter(prefix="/auth", tags=["auth"])


def _build_manager_out(manager: Manager) -> ManagerOut:
    stats = gamification_stats(manager)
    return ManagerOut(
        id=manager.id,
        username=manager.username,
        email=manager.email,
        overall_points=manager.overall_points,
        is_admin=manager.is_admin,
        created_at=manager.created_at,
        gamification=GamificationOut(
            xp=stats.xp,
            level=stats.level,
            xp_into_level=stats.xp_into_level,
            xp_for_level=stats.xp_for_level,
            im_balance=stats.im_balance,
        ),
    )


@router.post("/register", response_model=ManagerOut, status_code=status.HTTP_201_CREATED)
def register(payload: ManagerCreate, db: Session = Depends(get_db)) -> ManagerOut:
    existing = db.execute(
        select(Manager).where((Manager.username == payload.username) | (Manager.email == payload.email))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Username or email already registered")

    manager = Manager(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    db.add(manager)
    db.commit()
    db.refresh(manager)
    return _build_manager_out(manager)


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> Token:
    """
    Uses OAuth2's standard form-encoded username/password body (not JSON) --
    this is what makes Swagger's "Authorize" button and OAuth2PasswordBearer
    work out of the box. From Next.js: POST as
    application/x-www-form-urlencoded, fields "username" and "password".
    """
    manager = db.execute(select(Manager).where(Manager.username == form_data.username)).scalar_one_or_none()
    if manager is None or not verify_password(form_data.password, manager.password_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not manager.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is deactivated")

    access_token = create_access_token(subject=str(manager.id))
    return Token(access_token=access_token)


@router.get("/me", response_model=ManagerOut)
def get_me(manager: Manager = Depends(get_current_manager)) -> ManagerOut:
    """Used by the frontend to restore session state (who's logged in,
    current points/XP/IM) from a stored token after a page reload."""
    return _build_manager_out(manager)
