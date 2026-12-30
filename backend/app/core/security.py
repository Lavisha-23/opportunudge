from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.session import get_db
from app.models.entities import User
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2 = OAuth2PasswordBearer(tokenUrl=f"{settings.api_v1_prefix}/auth/login")
def hash_password(password: str): return pwd.hash(password)
def verify_password(password: str, hashed: str): return pwd.verify(password, hashed)
def create_access_token(user_id: int):
    exp=datetime.now(timezone.utc)+timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({"sub":str(user_id),"exp":exp},settings.jwt_secret,algorithm=settings.jwt_algorithm)
def get_current_user(token: str=Depends(oauth2), db: Session=Depends(get_db)):
    err=HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Invalid authentication credentials",headers={"WWW-Authenticate":"Bearer"})
    try: uid=int(jwt.decode(token,settings.jwt_secret,algorithms=[settings.jwt_algorithm])["sub"])
    except (JWTError,ValueError,KeyError): raise err
    user=db.get(User,uid)
    if not user or not user.is_active: raise err
    return user
