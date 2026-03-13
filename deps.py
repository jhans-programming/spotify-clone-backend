# deps.py
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
import jwt
from jwt.exceptions import InvalidTokenError

from database import SessionLocal # Or wherever your get_db function lives
import models
from config import settings

# This tells FastAPI where the client should send their username and password to get a token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """
    Validates the token, extracts the username, and fetches the user from the DB.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Decode the token using our secret key
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception
        
    # Fetch the user from the database
    user = db.query(models.User).filter(models.User.user_name == username).first()
    if user is None:
        raise credentials_exception
        
    return user

def get_current_author(
    current_user: models.User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """
    Ensures the logged-in user has the 'author' role, and returns 
    their specific Author database profile.
    """
    # 1. Check the role
    if current_user.role != "author":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform author actions"
        )
    
    # 2. Fetch and return their author profile so we have their `author_id`
    author_profile = db.query(models.Author).filter(models.Author.user_id == current_user.userid).first()
    
    if not author_profile:
        raise HTTPException(status_code=404, detail="Author profile not found")
        
    return author_profile