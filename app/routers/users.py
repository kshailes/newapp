from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import UserCreate, UserRead
from app.security import hash_password

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/{user_id}", response_model=UserRead)
def get_users(user_id: int, db: DbSession, current_user: CurrentUser):
    if user_id != current_user.id:
        raise HTTPException(status_code=404, detail="User not found")
    return current_user


@router.get("", response_model=list[UserRead])
def list_users(
    db: DbSession,
    current_user: CurrentUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
):
    stmt = (
        select(User)
        .order_by(User.id)
        .offset(skip)
        .limit(limit)
        .where(User.id == current_user.id)
    )
    return db.scalars(stmt).all()


@router.post("/register", response_model=UserRead, status_code=201)
def create_user(db: DbSession, payload: UserCreate) -> User:
    user = db.scalars(select(User).where(User.email == payload.email)).first()
    if user is not None:
        raise HTTPException(status_code=409, detail="User already exists")
    user = User(
        **payload.model_dump(exclude={"password"}),
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="User already exists")
    db.refresh(user)
    return user
