import re
from pathlib import Path


class FileStore:
    """Fichiers texte d'un seul dossier (pas de sous-dossiers), avec une extension imposée."""

    def __init__(self, directory: Path, ext: str):
        self.dir = directory.resolve()
        self.dir.mkdir(parents=True, exist_ok=True)
        self.ext = ext
        self._name = re.compile(rf"[\w\- .]{{1,100}}{re.escape(ext)}")

    def _path(self, name: str) -> Path:
        if not self._name.fullmatch(name) or name.startswith("."):
            raise ValueError(f"Nom invalide (lettres, chiffres, espaces, - _ . et extension {self.ext}).")
        path = (self.dir / name).resolve()
        if path.parent != self.dir:  # empêche ../ et les sous-dossiers
            raise ValueError("Chemin invalide.")
        return path

    def list(self) -> list[dict]:
        out = []
        for p in sorted(self.dir.glob(f"*{self.ext}"), key=lambda p: p.name.lower()):
            st = p.stat()
            out.append({"name": p.name, "size": st.st_size, "updated": st.st_mtime})
        return out

    def read(self, name: str) -> str:
        return self._path(name).read_text(encoding="utf-8")

    def create(self, name: str, content: str = "") -> None:
        with self._path(name).open("x", encoding="utf-8") as f:  # "x" : erreur si le fichier existe
            f.write(content)

    def save(self, name: str, content: str) -> None:
        path = self._path(name)
        if not path.exists():
            raise FileNotFoundError(name)
        path.write_text(content, encoding="utf-8")

    def rename(self, old: str, new: str) -> None:
        src, dst = self._path(old), self._path(new)
        if dst.exists():
            raise FileExistsError(new)
        src.rename(dst)

    def delete(self, name: str) -> None:
        self._path(name).unlink()
