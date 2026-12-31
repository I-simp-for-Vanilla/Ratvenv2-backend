from fastapi import APIRouter, Depends, HTTPException

from ..services import googleScholar

router = APIRouter(prefix="/scholar", tags=["scholar"])

@router.get("")
def get_databases(q, hl="fr", as_ylo = 2022, num=20, start=0):
    result = googleScholar.searchGoogleScholar(q, hl, as_ylo, num, start)
    return result

@router.get("/credits")
def get_credits():
    try:
        return googleScholar.getSerpApiCredits()
    except RuntimeError as e:
        raise HTTPException(502, str(e))
