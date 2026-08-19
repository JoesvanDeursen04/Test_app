"""
Shared FastAPI dependencies: current-manager auth and an admin-only guard.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Manager
from app.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_manager(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Manager:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        manager_id = payload.get("sub")
        if manager_id is None:
            raise credentials_error
    except JWTError:
        raise credentials_error

    manager = db.get(Manager, int(manager_id))
    if manager is None or not manager.is_active:
        raise credentials_error
    return manager


def require_admin(manager: Manager = Depends(get_current_manager)) -> Manager:
    if not manager.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return manager
