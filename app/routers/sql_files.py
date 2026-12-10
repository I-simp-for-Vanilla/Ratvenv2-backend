from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..services import sql_files

router = APIRouter(prefix="/sql-files", tags=["sql-files"])

class FileIn(BaseModel): name: str; content: str = ""
class ContentIn(BaseModel): content: str
class RenameIn(BaseModel): new_name: str

def _call(fn, *args):
    try: return fn(*args)
    except FileNotFoundError: raise HTTPException(404, "Fichier introuvable")
    except FileExistsError: raise HTTPException(409, "Ce fichier existe déjà")
    except ValueError as e: raise HTTPException(422, str(e))

@router.get("")
def list_(): return sql_files.list_files()

@router.post("", status_code=201)
def create(body: FileIn):
    _call(sql_files.create, body.name, body.content); return {"name": body.name}

@router.get("/{name}")
def read(name: str): return {"name": name, "content": _call(sql_files.read, name)}

@router.put("/{name}")
def save(name: str, body: ContentIn):
    _call(sql_files.save, name, body.content); return {"name": name}

@router.patch("/{name}")
def rename(name: str, body: RenameIn):
    _call(sql_files.rename, name, body.new_name); return {"name": body.new_name}

@router.delete("/{name}", status_code=204)
def delete(name: str): _call(sql_files.delete, name)