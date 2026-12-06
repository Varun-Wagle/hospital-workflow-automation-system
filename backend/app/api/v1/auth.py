from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, get_current_auth, require_permission
from app.core.database import get_db
from app.core.security import create_access_token, verify_password
from app.models.auth import RolePolicy, User
from app.schemas.auth import (
    DemoSwitchRequest,
    LoginRequest,
    RolePolicyOut,
    RolePolicyUpdate,
    TokenResponse,
    UserOut,
)


router = APIRouter(prefix="/auth", tags=["Authentication & Authority"])


def _issue_token_for_user(db: Session, user: User) -> TokenResponse:
    policy = db.get(RolePolicy, user.role)
    if not policy:
        raise HTTPException(status_code=403, detail=f"Policy missing for role {user.role}")
    token = create_access_token(str(user.id), {"role": user.role})
    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user),
        policy=RolePolicyOut.model_validate(policy),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")
    return _issue_token_for_user(db, user)


@router.post("/demo-switch", response_model=TokenResponse)
def demo_switch_role(payload: DemoSwitchRequest, db: Session = Depends(get_db)):
    """Switch active seeded persona in development/demo environments to inspect RBAC data masking."""
    user = db.scalar(select(User).where(User.role == payload.role, User.is_active.is_(True)))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active demo user found for role '{payload.role}'",
        )
    return _issue_token_for_user(db, user)


@router.get("/me", response_model=TokenResponse)
def get_me(auth: AuthContext = Depends(get_current_auth)):
    token = create_access_token(str(auth.user.id), {"role": auth.user.role})
    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(auth.user),
        policy=RolePolicyOut.model_validate(auth.policy),
    )


@router.get("/policies", response_model=List[RolePolicyOut])
def list_role_policies(
    db: Session = Depends(get_db),
    _: AuthContext = Depends(get_current_auth),
):
    return list(db.scalars(select(RolePolicy).order_by(RolePolicy.authority_level.asc())))


@router.patch("/policies/{role}", response_model=RolePolicyOut)
def update_role_policy(
    role: str,
    payload: RolePolicyUpdate,
    db: Session = Depends(get_db),
    auth: AuthContext = Depends(require_permission("can_manage_policies")),
):
    policy = db.get(RolePolicy, role)
    if not policy:
        raise HTTPException(status_code=404, detail=f"Role '{role}' not found")

    if role == "super_admin" and payload.can_manage_policies is False:
        raise HTTPException(
            status_code=400,
            detail="Cannot revoke policy management from super_admin",
        )

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(policy, field, value)

    db.add(policy)
    db.commit()
    db.refresh(policy)
    return policy
