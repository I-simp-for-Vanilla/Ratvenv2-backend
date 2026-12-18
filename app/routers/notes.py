from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..services.file_store import FileStore
from ..services.terminal import ROOT_DIR

router = APIRouter(prefix="/notes", tags=["notes"])
store = FileStore(ROOT_DIR / "notes", ".md")  # dossier « notes » sous la racine du terminal


class NoteIn(BaseModel):
    name: str
    content: str = ""


class ContentIn(BaseModel):
    content: str


class RenameIn(BaseModel):
    new_name: str


def _call(fn, *args):
    try:
        return fn(*args)
    except FileNotFoundError:
        raise HTTPException(404, "Note introuvable")
    except FileExistsError:
        raise HTTPException(409, "Une note porte déjà ce nom")
    except ValueError as e:
        raise HTTPException(422, str(e))


@router.get("")
def list_notes():
    return store.list()


@router.post("", status_code=201)
def create_note(body: NoteIn):
    _call(store.create, body.name, body.content)
    return {"name": body.name}


@router.get("/{name}")
def read_note(name: str):
    return {"name": name, "content": _call(store.read, name)}


@router.put("/{name}")
def save_note(name: str, body: ContentIn):
    _call(store.save, name, body.content)
    return {"name": name}


@router.patch("/{name}")
def rename_note(name: str, body: RenameIn):
    _call(store.rename, name, body.new_name)
    return {"name": body.new_name}


@router.delete("/{name}", status_code=204)
def delete_note(name: str):
    _call(store.delete, name)
