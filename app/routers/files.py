from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..services.file_store import FileStore


class CreateIn(BaseModel):
    path: str
    type: Literal["file", "folder"] = "file"
    content: str = ""


class ContentIn(BaseModel):
    content: str


class MoveIn(BaseModel):
    new_path: str


def _call(fn, *args):
    try:
        return fn(*args)
    except FileNotFoundError:
        raise HTTPException(404, "Introuvable (le dossier parent existe-t-il ?)")
    except FileExistsError:
        raise HTTPException(409, "Un élément porte déjà ce nom")
    except (ValueError, NotADirectoryError, IsADirectoryError) as e:
        raise HTTPException(422, str(e) or "Chemin invalide")


def make_files_router(prefix: str, store: FileStore, tag: str) -> APIRouter:
    """Routes communes aux fichiers rangés par dossiers (notes, fichiers SQL…)."""
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.get("")
    def tree():
        return store.tree()  # liste à plat : [{ path, name, type: "file" | "folder", … }]

    @router.post("", status_code=201)
    def create(body: CreateIn):
        _call(store.create, body.path, body.content, body.type)
        return {"path": body.path}

    @router.get("/{path:path}")
    def read(path: str):
        return {"path": path, "content": _call(store.read, path)}

    @router.put("/{path:path}")
    def save(path: str, body: ContentIn):
        _call(store.save, path, body.content)
        return {"path": path}

    @router.patch("/{path:path}")
    def move(path: str, body: MoveIn):  # renommer ou déplacer (fichier ou dossier)
        _call(store.move, path, body.new_path)
        return {"path": body.new_path}

    @router.delete("/{path:path}", status_code=204)
    def delete(path: str):  # fichier, ou dossier et tout son contenu
        _call(store.delete, path)

    return router
