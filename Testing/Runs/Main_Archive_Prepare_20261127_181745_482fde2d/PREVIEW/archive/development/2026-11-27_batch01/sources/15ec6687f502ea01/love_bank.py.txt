"""Authenticated, read-only Love Bank endpoints. No push notifications."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user_id
from app.schemas.love_bank import LoveBankSummary, LoveBankInsights, LoveBankHistory
from app.services.love_bank import read_love_bank, read_love_bank_insights, read_love_bank_history

router = APIRouter(prefix="/couples", tags=["love-bank"])


def _handle_error(exc: Exception):
    if isinstance(exc, LookupError):
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if isinstance(exc, ValueError):
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    raise exc


@router.get("/{couple_id}/love-bank", response_model=LoveBankSummary)
def get_love_bank(couple_id: UUID, actor: UUID = Depends(get_current_user_id), db: Session = Depends(get_db)):
    try:
        return read_love_bank(db, couple_id=couple_id, actor=actor)
    except (LookupError, ValueError) as exc:
        _handle_error(exc)


@router.get("/{couple_id}/love-bank/insights", response_model=LoveBankInsights)
def get_love_bank_insights(
    couple_id: UUID,
    days: int = Query(30, ge=7, le=90),
    include_message: bool = Query(True),
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        return read_love_bank_insights(db, couple_id=couple_id, actor=actor, days=days, include_message=include_message)
    except (LookupError, ValueError) as exc:
        _handle_error(exc)


@router.get("/{couple_id}/love-bank/history", response_model=LoveBankHistory)
def get_love_bank_history(
    couple_id: UUID,
    limit: int = Query(10, ge=1, le=20),
    actor: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    try:
        return read_love_bank_history(db, couple_id=couple_id, actor=actor, limit=limit)
    except (LookupError, ValueError) as exc:
        _handle_error(exc)
