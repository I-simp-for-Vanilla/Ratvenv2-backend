import re
from pathlib import Path
from .terminal import ROOT_DIR

SQL_DIR = (ROOT_DIR / "sql").resolve()
SQL_DIR.mkdir(parents=True, exist_ok=True)
_NAME = re.compile(r"[\w\- .]{1,100}\.sql")

def _path(name: str) -> Path:
    if not _NAME.fullmatch(name) or name.startswith("."):
        raise ValueError("Nom invalide (lettres, chiffres, espaces, - _ . et extension .sql).")
    path = (SQL_DIR / name).resolve()
    if path.parent != SQL_DIR:  # empêche ../ et sous-dossiers
        raise ValueError("Chemin invalide.")
    return path

def list_files():
    out = []
    for p in sorted(SQL_DIR.glob("*.sql"), key=lambda p: p.name.lower()):
        st = p.stat()
        out.append({"name": p.name, "size": st.st_size, "updated": st.st_mtime})
    return out

def read(name): return _path(name).read_text(encoding="utf-8")

def create(name, content=""):
    with _path(name).open("x", encoding="utf-8") as f:  # "x" : erreur si le fichier existe
        f.write(content)

def save(name, content):
    p = _path(name)
    if not p.exists():
        raise FileNotFoundError(name)
    p.write_text(content, encoding="utf-8")

def rename(old, new):
    src, dst = _path(old), _path(new)
    if dst.exists():
        raise FileExistsError(new)
    src.rename(dst)

def delete(name): _path(name).unlink()