"""CoupleJudge API with verified WeChat sessions. Tests may override the actor dependency."""
from fastapi import FastAPI
from app.api.auth import router as auth_router
from app.api.couples import router as couples_router
from app.api.decisions import router as decisions_router
from app.api.outcomes import router as outcomes_router
from app.api.outcome_reviews import router as outcome_reviews_router
from app.api.outcome_revisions import router as outcome_revisions_router
from app.api.love_bank import router as love_bank_router
from app.api.recommendations import router as recommendations_router
from app.api.decision_constraints import router as constraint_router
from app.api.decision_invitations import router as invitation_router

app = FastAPI(title="CoupleJudge API", version="0.22.9.7-dev")
app.include_router(couples_router, prefix="/api/v1")
app.include_router(decisions_router, prefix="/api/v1")
app.include_router(outcomes_router, prefix="/api/v1")
app.include_router(outcome_reviews_router, prefix="/api/v1")
app.include_router(outcome_revisions_router, prefix="/api/v1")
app.include_router(love_bank_router, prefix="/api/v1")
app.include_router(recommendations_router, prefix="/api/v1")
app.include_router(constraint_router, prefix="/api/v1")
app.include_router(invitation_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "phase": "step22_9_7-wechat-auth"}
