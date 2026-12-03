from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import REVOKED_TOKENS, get_current_user, get_db
from app.api.serializers import serialize_user
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.models import Role, User
from app.schemas import TokenResponse, UserLogin, UserOut, UserRegister, UserUpdate
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(req: UserRegister, request: Request, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == req.email.lower().strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists.",
        )

    role = db.query(Role).filter(Role.name == req.role_name).first()
    if not role:
        role = db.query(Role).filter(Role.name == "healthcare_professional").first()
        if not role:
            raise HTTPException(status_code=500, detail="Default role configuration missing.")

    user = User(
        email=req.email.lower().strip(),
        full_name=req.full_name.strip(),
        hashed_password=get_password_hash(req.password),
        role_id=role.id,
        department=req.department.strip() or "Diagnostic Radiology",
        license_number=req.license_number.strip(),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(
        subject=user.id,
        extra_claims={"email": user.email, "role": role.name},
    )

    log_audit_event(
        db,
        action="user_registered",
        user=user,
        resource_type="User",
        resource_id=str(user.id),
        details={"email": user.email, "role": role.name},
        ip_address=request.client.host if request.client else "",
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserOut(**serialize_user(user)),
    )


@router.post("/login", response_model=TokenResponse)
def login(req: UserLogin, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email.lower().strip()).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated. Contact an administrator.",
        )

    user.last_login = datetime.now(timezone.utc)
    db.commit()

    token = create_access_token(
        subject=user.id,
        extra_claims={"email": user.email, "role": user.role.name if user.role else ""},
    )

    log_audit_event(
        db,
        action="user_login",
        user=user,
        resource_type="User",
        resource_id=str(user.id),
        details={"email": user.email},
        ip_address=request.client.host if request.client else "",
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserOut(**serialize_user(user)),
    )


@router.post("/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        REVOKED_TOKENS.add(token)

    log_audit_event(
        db,
        action="user_logout",
        user=current_user,
        resource_type="User",
        resource_id=str(current_user.id),
        ip_address=request.client.host if request.client else "",
    )
    return {"message": "Successfully logged out."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut(**serialize_user(current_user))


@router.put("/profile", response_model=UserOut)
def update_profile(
    req: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if req.full_name is not None:
        current_user.full_name = req.full_name.strip()
    if req.department is not None:
        current_user.department = req.department.strip()
    if req.license_number is not None:
        current_user.license_number = req.license_number.strip()

    db.commit()
    db.refresh(current_user)

    log_audit_event(
        db,
        action="profile_updated",
        user=current_user,
        resource_type="User",
        resource_id=str(current_user.id),
    )
    return UserOut(**serialize_user(current_user))
