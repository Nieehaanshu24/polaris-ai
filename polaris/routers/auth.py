import os
import logging
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
import bcrypt
import jwt

from db.database import get_db
from models.schemas import User
from core.config import config

logger = logging.getLogger("polaris.routers.auth")
router = APIRouter(prefix="/api/auth", tags=["auth"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login", auto_error=False)

# Schemas
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class GoogleAuthRequest(BaseModel):
    token: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: dict

# Helpers
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=config.jwt_expiry_hours)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, config.jwt_secret, algorithm=config.jwt_algorithm)
    return encoded_jwt

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception
    try:
        payload = jwt.decode(token, config.jwt_secret, algorithms=[config.jwt_algorithm])
        email: str = payload.get("email")
        user_id: int = payload.get("user_id")
        if email is None or user_id is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user

@router.post("/register", response_model=TokenResponse)
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    hashed = hash_password(user_data.password)
    user = User(
        email=user_data.email,
        hashed_password=hashed,
        full_name=user_data.full_name,
        auth_provider="local"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    token_data = {"user_id": user.id, "email": user.email}
    access_token = create_access_token(token_data)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name}
    }

@router.post("/login", response_model=TokenResponse)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or not user.hashed_password or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    user.last_login = datetime.utcnow()
    db.commit()
    
    token_data = {"user_id": user.id, "email": user.email}
    access_token = create_access_token(token_data)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name}
    }

@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "auth_provider": current_user.auth_provider,
        "created_at": current_user.created_at,
        "last_login": current_user.last_login
    }

@router.post("/google", response_model=TokenResponse)
def google_auth(payload: GoogleAuthRequest, db: Session = Depends(get_db)):
    token = payload.token
    email = None
    full_name = None
    
    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as google_requests
        idinfo = id_token.verify_oauth2_token(token, google_requests.Request())
        email = idinfo.get('email')
        full_name = idinfo.get('name')
    except Exception as e:
        logger.error(f"Google ID token verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google OAuth token. Verification failed."
        )

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to retrieve email from Google token"
        )
        
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            full_name=full_name,
            auth_provider="google"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        user.last_login = datetime.utcnow()
        db.commit()
        
    token_data = {"user_id": user.id, "email": user.email}
    access_token = create_access_token(token_data)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name}
    }

# --- Google Workspace Ingestion Authentication ---

class GoogleConnectRequest(BaseModel):
    access_token: str
    expires_in: Optional[int] = 3600
    email: Optional[str] = None

@router.post("/google/connect")
def google_connect(
    payload: GoogleConnectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        from models.schemas import GoogleOAuthToken
        # Check if user already has a token
        token_record = db.query(GoogleOAuthToken).filter(GoogleOAuthToken.user_id == current_user.id).first()
        expires_at = datetime.utcnow() + timedelta(seconds=payload.expires_in)
        
        email = payload.email
        if not email:
            import httpx
            res = httpx.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {payload.access_token}"}
            )
            if res.status_code == 200:
                email = res.json().get("email")
        
        if token_record:
            token_record.access_token = payload.access_token
            token_record.expires_at = expires_at
            if email:
                token_record.google_email = email
            token_record.updated_at = datetime.utcnow()
        else:
            token_record = GoogleOAuthToken(
                user_id=current_user.id,
                access_token=payload.access_token,
                expires_at=expires_at,
                google_email=email
            )
            db.add(token_record)
            
        db.commit()
        return {"success": True, "email": email}
    except Exception as e:
        logger.error(f"Failed to connect Google account: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to connect Google account: {str(e)}"
        )

@router.get("/google/status")
def google_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from models.schemas import GoogleOAuthToken
    token_record = db.query(GoogleOAuthToken).filter(GoogleOAuthToken.user_id == current_user.id).first()
    if not token_record:
        return {"connected": False}
    
    is_expired = token_record.expires_at < datetime.utcnow()
    return {
        "connected": True,
        "email": token_record.google_email,
        "expired": is_expired,
        "expires_at": token_record.expires_at
    }

@router.post("/google/disconnect")
def google_disconnect(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from models.schemas import GoogleOAuthToken
    token_record = db.query(GoogleOAuthToken).filter(GoogleOAuthToken.user_id == current_user.id).first()
    if token_record:
        db.delete(token_record)
        db.commit()
    return {"success": True}

@router.get("/google/url")
def google_oauth_url(
    state: str,
):
    client_id = os.getenv("GOOGLE_DRIVE_CLIENT_ID", "")
    redirect_uri = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8000/api/auth/google/callback")
    if not client_id:
        raise HTTPException(status_code=400, detail="Google Client ID not configured on server.")
    
    scopes = "https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/spreadsheets https://www.googleapis.com/auth/drive.file"
    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={client_id}&"
        f"redirect_uri={redirect_uri}&"
        f"response_type=code&"
        f"scope={scopes}&"
        f"access_type=offline&"
        f"prompt=consent&"
        f"state={state}"
    )
    return {"url": auth_url}

@router.get("/google/callback")
def google_oauth_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db)
):
    try:
        payload = jwt.decode(state, config.jwt_secret, algorithms=[config.jwt_algorithm])
        user_id = payload.get("user_id")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid state token")
    
    client_id = os.getenv("GOOGLE_DRIVE_CLIENT_ID", "")
    client_secret = os.getenv("GOOGLE_DRIVE_CLIENT_SECRET", "")
    redirect_uri = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8000/api/auth/google/callback")
    
    if not client_id or not client_secret:
        raise HTTPException(status_code=400, detail="Google Client ID or Secret not configured.")
        
    import httpx
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code"
    }
    
    res = httpx.post(token_url, data=data)
    if res.status_code != 200:
        raise HTTPException(status_code=400, detail=f"Failed token exchange: {res.text}")
        
    token_data = res.json()
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")
    expires_in = token_data.get("expires_in", 3600)
    expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
    
    userinfo_res = httpx.get(
        "https://www.googleapis.com/oauth2/v3/userinfo",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    email = userinfo_res.json().get("email") if userinfo_res.status_code == 200 else None
    
    from models.schemas import GoogleOAuthToken
    token_record = db.query(GoogleOAuthToken).filter(GoogleOAuthToken.user_id == user_id).first()
    if token_record:
        token_record.access_token = access_token
        if refresh_token:
            token_record.refresh_token = refresh_token
        token_record.expires_at = expires_at
        if email:
            token_record.google_email = email
        token_record.updated_at = datetime.utcnow()
    else:
        token_record = GoogleOAuthToken(
            user_id=user_id,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=expires_at,
            google_email=email
        )
        db.add(token_record)
    db.commit()
    
    html_content = """
    <html>
    <script>
        window.opener.postMessage({ type: 'GOOGLE_AUTH_SUCCESS' }, '*');
        window.close();
    </script>
    <body>
        <p>Authentication successful! You can close this window now.</p>
    </body>
    </html>
    """
    from fastapi.responses import HTMLResponse
    return HTMLResponse(content=html_content)

