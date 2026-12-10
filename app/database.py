import json
import threading
from contextlib import contextmanager
from pathlib import Path

import mysql.connector
from fastapi import HTTPException
from mysql.connector import pooling

from .config import settings

pool = pooling.MySQLConnectionPool(
    pool_name="sgbd_pool",
    pool_size=settings.pool_size,
    host=settings.db_host,
    port=settings.db_port,
    user=settings.db_user,
    password=settings.db_password,
)

CONNECTORS_FILE = Path(__file__).resolve().parent.parent / "connectors.json"  # ← adapte l'emplacement

_pools: dict[int, pooling.MySQLConnectionPool] = {}
_lock = threading.Lock()


def load_connectors() -> dict[int, dict]:
    """Relu à chaque appel : une modification du fichier est prise en compte sans redémarrer."""
    try:
        items = json.loads(CONNECTORS_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    return {int(c["id"]): c for c in items}


def _pool_for(connector_id: int | None) -> pooling.MySQLConnectionPool:
    if not connector_id:  # None ou 0 : connecteur par défaut (celui de settings)
        return pool
    with _lock:
        p = _pools.get(connector_id)
        if p is None:
            cfg = load_connectors()[connector_id]  # KeyError si inconnu
            p = pooling.MySQLConnectionPool(
                pool_name=f"sgbd_pool_{connector_id}",
                pool_size=cfg.get("pool_size", min(settings.pool_size, 5)),
                host=cfg["host"], port=cfg.get("port", 3306),
                user=cfg["user"], password=cfg["password"],
            )
            _pools[connector_id] = p
        return p


def forget_pool(connector_id: int) -> None:
    """À appeler si la configuration d'un connecteur change : son pool sera recréé au prochain appel."""
    with _lock:
        _pools.pop(connector_id, None)


@contextmanager
def connection(connector_id: int | None = None, database: str | None = None):
    try:
        conn = _pool_for(connector_id).get_connection()
    except KeyError:
        raise HTTPException(404, f"Connecteur {connector_id} inconnu")
    except mysql.connector.Error as e:
        raise HTTPException(502, f"Connexion impossible : {e}")
    try:
        if database:
            try:
                conn.database = database  # équivalent de USE, sans injection possible
            except mysql.connector.Error as e:
                raise HTTPException(404, f"Base inconnue ou inaccessible : {e}")
        yield conn
    finally:
        conn.close()  # rend la connexion au pool


# Dépendance FastAPI : les routes existantes (Depends(get_connection)) continuent de fonctionner
def get_connection(connector_id: int | None = None, database: str | None = None):
    with connection(connector_id, database) as conn:
        yield conn