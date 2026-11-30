from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Note, User
from app.schemas import NoteCreate, NoteRead, NoteUpdate

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]

router = APIRouter(prefix="/notes", tags=["notes"])


def get_note_or_404(db: Session, note_id: int, user_id: int) -> Note:
    note = db.scalars(
        select(Note).where(Note.user_id == user_id, Note.id == note_id)
    ).first()
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.get("/{note_id}", response_model=NoteRead)
def get_note(note_id: int, db: DbSession, current_user: CurrentUser):
    return get_note_or_404(db=db, note_id=note_id, user_id=current_user.id)


@router.get("", response_model=list[NoteRead])
def list_notes(
    db: DbSession,
    current_user: CurrentUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
):
    stmt = (
        select(Note)
        .order_by(Note.id)
        .offset(skip)
        .limit(limit)
        .where(Note.user_id == current_user.id)
    )
    return db.scalars(stmt).all()


@router.post("", response_model=NoteRead, status_code=201)
def create_note(payload: NoteCreate, db: DbSession, current_user: CurrentUser):
    note = Note(**payload.model_dump(), user_id=current_user.id)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.patch("/{note_id}", response_model=NoteRead)
def update_note(
    note_id: int, payload: NoteUpdate, db: DbSession, current_user: CurrentUser
):
    note = get_note_or_404(db=db, note_id=note_id, user_id=current_user.id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, key, value)
    db.commit()
    db.refresh(note)
    return note


@router.delete("/{note_id}", status_code=204)
def delete_note(note_id: int, db: DbSession, current_user: CurrentUser):
    note = get_note_or_404(db=db, note_id=note_id, user_id=current_user.id)
    db.delete(note)
    db.commit()
