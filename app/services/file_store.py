import os
import re
import shutil
from pathlib import Path

SEGMENT = re.compile(r"[\w\- .]{1,100}")
MAX_DEPTH = 6


class FileStore:
    """Fichiers texte rangés dans un dossier racine, avec sous-dossiers.
    Les chemins sont relatifs à la racine : « dossier/sous-dossier/fichier.md »."""

    def __init__(self, directory: Path, ext: str):
        self.dir = directory.resolve()
        self.dir.mkdir(parents=True, exist_ok=True)
        self.ext = ext.lower()

    # ---------- validation ----------
    def _parts(self, path: str) -> list[str]:
        if not path or path.startswith("/") or "\\" in path:
            raise ValueError("Chemin invalide.")
        parts = path.split("/")
        if len(parts) > MAX_DEPTH:
            raise ValueError(f"Arborescence trop profonde ({MAX_DEPTH} niveaux maximum).")
        for seg in parts:
            if not SEGMENT.fullmatch(seg) or seg.startswith(".") or seg != seg.strip():
                raise ValueError("Nom invalide (lettres, chiffres, espaces, - _ . uniquement).")
        return parts

    def _is_file_name(self, name: str) -> bool:
        return name.lower().endswith(self.ext) and len(name) > len(self.ext)

    def _resolve(self, path: str, kind: str | None = None) -> Path:
        """kind = 'file' ou 'folder' impose les règles de nommage (création, déplacement)."""
        parts = self._parts(path)
        if kind == "file" and not self._is_file_name(parts[-1]):
            raise ValueError(f"Un fichier doit se terminer par {self.ext}.")
        if kind and any(p.lower().endswith(self.ext) for p in (parts if kind == "folder" else parts[:-1])):
            raise ValueError(f"Un dossier ne peut pas se terminer par {self.ext}.")
        full = self.dir.joinpath(*parts).resolve()  # suit les liens symboliques : on vérifie la destination réelle
        if full == self.dir or not full.is_relative_to(self.dir):
            raise ValueError("Chemin invalide.")
        return full

    # ---------- lecture ----------
    def tree(self) -> list[dict]:
        out = []
        for root, dirs, files in os.walk(self.dir):
            rel = Path(root).relative_to(self.dir)
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not os.path.islink(os.path.join(root, d)))
            for d in dirs:
                out.append({"path": (rel / d).as_posix(), "name": d, "type": "folder"})
            for f in sorted(files):
                full = os.path.join(root, f)
                if f.startswith(".") or not self._is_file_name(f) or os.path.islink(full):
                    continue
                st = os.stat(full)
                out.append({"path": (rel / f).as_posix(), "name": f, "type": "file", "size": st.st_size, "updated": st.st_mtime})
        return out

    def read(self, path: str) -> str:
        return self._resolve(path, "file").read_text(encoding="utf-8")

    # ---------- écriture ----------
    def create(self, path: str, content: str = "", kind: str = "file") -> None:
        p = self._resolve(path, kind)
        if kind == "folder":
            p.mkdir()  # le dossier parent doit exister ; FileExistsError si le dossier existe
        else:
            with p.open("x", encoding="utf-8") as f:  # "x" : erreur si le fichier existe
                f.write(content)

    def save(self, path: str, content: str) -> None:
        p = self._resolve(path, "file")
        if not p.is_file():
            raise FileNotFoundError(path)
        p.write_text(content, encoding="utf-8")

    def move(self, old: str, new: str) -> None:
        """Renomme ou déplace un fichier ou un dossier."""
        src = self._resolve(old)
        if not src.exists():
            raise FileNotFoundError(old)
        kind = "folder" if src.is_dir() else "file"
        self._resolve(old, kind)
        dst = self._resolve(new, kind)
        if dst.exists() and not dst.samefile(src):  # samefile : renommage qui ne change que la casse
            raise FileExistsError(new)
        if kind == "folder" and dst.is_relative_to(src) and dst != src:
            raise ValueError("Impossible de déplacer un dossier dans lui-même.")
        if not dst.parent.is_dir():
            raise FileNotFoundError(new)
        src.rename(dst)

    def delete(self, path: str) -> None:
        """Supprime un fichier, ou un dossier avec tout son contenu."""
        p = self._resolve(path)
        if not p.exists():
            raise FileNotFoundError(path)
        if p.is_dir():
            shutil.rmtree(p)
        else:
            self._resolve(path, "file")
            p.unlink()
