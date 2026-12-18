"""Protected resources. Authorization is enforced here, on the backend."""
import pandas as pd
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from api.security.deps import current_principal, require_permission
from api.security.jwt_local import REVOKED_JTI
from src.expert import combine_risk
from src.recommender import recommend

router = APIRouter(prefix="/api", tags=["protected resources"])


class Transaction(BaseModel):
    amount: float = Field(ge=0)
    hour: int = Field(ge=0, le=23)
    distance_km: float = Field(ge=0)
    velocity_1h: int = Field(ge=0)
    failed_attempts: int = Field(ge=0)


@router.get("/me")
def me(principal: dict = Depends(current_principal)):
    """Any authenticated caller (local JWT or Auth0)."""
    return {"sub": principal["sub"], "source": principal["_source"],
            "permissions": principal.get("permissions", [])}


@router.get("/recommendations")
def recommendations(q: str = "quiero ahorrar y proteger a mi familia",
                    principal: dict = Depends(require_permission("read:recommendations"))):
    """Protected resource #1 - hybrid recommender (permission read:recommendations)."""
    result = recommend(q)
    return {"user": principal["sub"], "items": result[["product", "category", "risk", "score"]].to_dict("records")}


@router.post("/fraud/analyze")
def analyze(tx: Transaction, principal: dict = Depends(require_permission("analyze:fraud"))):
    """Protected resource #2 - expert fraud rules (permission analyze:fraud)."""
    row = pd.Series(tx.model_dump())
    rule_probability = min(combine_risk(0.0, row)["rule_score"] / 5, 1)
    return {"analyst": principal["sub"], **combine_risk(rule_probability, row)}


@router.get("/admin/audit")
def audit(principal: dict = Depends(require_permission("read:audit"))):
    """Protected resource #3 - admin only (permission read:audit)."""
    return {"admin": principal["sub"], "revoked_tokens": len(REVOKED_JTI)}
