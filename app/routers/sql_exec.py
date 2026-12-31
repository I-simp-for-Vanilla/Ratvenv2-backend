import time
from decimal import Decimal
import sqlparse
from fastapi import APIRouter
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

from ..database import connection

router = APIRouter(prefix="/sql", tags=["sql"])
MAX_ROWS = 1000

class ExecuteIn(BaseModel):
    sql: str
    database: str | None = None
    connector_id: int | None = None

def _col_type(values):
    vals = [v for v in values if v is not None]
    return "decimal" if vals and all(isinstance(v, (int, float, Decimal)) for v in vals) else "varchar"

@router.post("/execute")
def execute(body: ExecuteIn):
    with connection(body.connector_id, body.database) as conn:
        results, failed = [], False
        for stmt in sqlparse.split(body.sql):
            if not sqlparse.format(stmt, strip_comments=True).strip():
                continue  # ligne vide ou commentaire seul
            t0 = time.perf_counter()
            cur = conn.cursor()
            try:
                cur.execute(stmt)
                ms = round((time.perf_counter() - t0) * 1000)
                if cur.description:  # SELECT, SHOW, DESCRIBE…
                    names = [d[0] for d in cur.description]
                    raw = cur.fetchmany(MAX_ROWS + 1)
                    rows = [r if isinstance(r, dict) else dict(zip(names, r)) for r in raw[:MAX_ROWS]]
                    results.append({
                        "statement": stmt, "ms": ms, "truncated": len(raw) > MAX_ROWS, "rows": rows,
                        "columns": [{"key": n, "label": n, "type": _col_type([r[n] for r in rows])} for n in names],
                    })
                else:                # INSERT, UPDATE, DDL…
                    results.append({"statement": stmt, "ms": ms, "rowcount": cur.rowcount})
            except Exception as e:
                results.append({"statement": stmt, "error": str(e)})
                failed = True
                break                # on s'arrête à la première erreur
            finally:
                cur.close()
        conn.rollback() if failed else conn.commit()
    print(jsonable_encoder({"results": results}))
    return jsonable_encoder({"results": results})