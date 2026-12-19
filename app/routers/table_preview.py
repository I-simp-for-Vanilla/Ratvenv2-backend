import datetime
import decimal
import re

from fastapi import APIRouter, Depends, HTTPException, Query

from ..database import get_connection

router = APIRouter(prefix="/databases", tags=["table-preview"])

IDENT = re.compile(r"[\w$]{1,64}")  # noms de base / table MySQL usuels


def _ident(name: str) -> str:
    """Les noms viennent de l'URL : on les valide, puis on les entoure de backticks."""
    if not IDENT.fullmatch(name):
        raise HTTPException(422, "Nom de base ou de table invalide")
    return f"`{name}`"


def _json(v):
    if isinstance(v, (bytes, bytearray)):
        return "0x" + v.hex() if len(v) <= 64 else f"<{len(v)} octets>"
    if isinstance(v, decimal.Decimal):
        return str(v)
    if isinstance(v, (datetime.datetime, datetime.date, datetime.time)):
        return v.isoformat()
    if isinstance(v, datetime.timedelta):
        return str(v)
    if isinstance(v, set):
        return sorted(v)
    return v


def _query(conn, sql: str):
    """Exécute la requête sur la connexion fournie par get_connection (qui se charge de la fermer / la rendre au pool)."""
    cur = conn.cursor()
    try:
        cur.execute(sql)
        return [d[0] for d in cur.description], cur.fetchall()
    except Exception as e:  # erreurs MySQL : base ou table inconnue, accès refusé…
        missing = "doesn't exist" in str(e) or "Unknown" in str(e)
        raise HTTPException(404 if missing else 400, str(e))
    finally:
        cur.close()


@router.get("/{db}/tables/{table}/columns")
def columns(db: str, table: str, conn=Depends(get_connection)):
    """Schéma d'une table, au format de DESCRIBE : Field, Type, Null, Key, Default, Extra."""
    names, rows = _query(conn, f"SHOW COLUMNS FROM {_ident(db)}.{_ident(table)}")
    return [dict(zip(names, map(_json, r))) for r in rows]


@router.get("/{db}/tables/{table}/rows")
def rows(db: str, table: str, limit: int = Query(5, ge=1, le=100), conn=Depends(get_connection)):
    """Les `limit` premières lignes d'une table."""
    names, data = _query(conn, f"SELECT * FROM {_ident(db)}.{_ident(table)} LIMIT {int(limit)}")
    return {"columns": names, "rows": [[_json(v) for v in r] for r in data]}