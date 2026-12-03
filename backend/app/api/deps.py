from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import User
from app.core.security import decode_token

bearer = HTTPBearer(auto_error=False)


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if credentials is None:
        raise HTTPException(401, "Authentication required")
    try:
        user_id, token_version = decode_token(credentials.credentials)
    except ValueError:
        raise HTTPException(401, "Invalid or expired access token")
    user = db.get(User, user_id)
    if not user or user.token_version != token_version:
        raise HTTPException(401, "Invalid or expired access token")
    return user
