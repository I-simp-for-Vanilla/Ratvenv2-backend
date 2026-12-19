import functools
import os
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/export", tags=["export"])

# Emplacements habituels de TeX Live, au cas où le serveur a été lancé avant l'installation ou depuis un terminal sans ce PATH (macOS : MacTeX / BasicTeX)
TEX_DIRS = ["/Library/TeX/texbin", "/usr/local/texlive/*/bin/*", "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin"]


@functools.lru_cache(maxsize=1)
def _tex_path() -> str:
    """PATH élargi avec les dossiers où TeX Live est installé."""
    import glob
    extra = [d for pattern in TEX_DIRS for d in sorted(glob.glob(pattern)) if os.path.isdir(d)]
    return os.pathsep.join([*extra, os.environ.get("PATH", "")])


def _tool(name: str):
    return shutil.which(name, path=_tex_path())

_slots = threading.Semaphore(2)  # au plus 2 compilations en même temps


class PdfIn(BaseModel):
    tex: str = Field(max_length=2_000_000)
    name: str = "note"


@functools.lru_cache(maxsize=1)
def _has_french() -> bool:
    try:
        out = subprocess.run([_tool("kpsewhich") or "kpsewhich", "frenchb.ldf"], capture_output=True, text=True, timeout=10, env={**os.environ, "PATH": _tex_path()}).stdout
        return bool(out.strip())
    except Exception:
        return False


def _errors(log: str) -> str:
    """Les messages d'erreur LaTeX (lignes « ! … ») avec la ligne fautive qui les suit."""
    lines = log.splitlines()
    out = []
    for i, line in enumerate(lines):
        if line.startswith("!"):
            out.append("\n".join(lines[i:i + 3]))
    return "\n\n".join(out[:5]) or "\n".join(lines[-15:])


def compile_pdf(tex: str) -> bytes:
    pdflatex = _tool("pdflatex")
    if not pdflatex:
        raise HTTPException(501, "pdflatex est introuvable par le serveur (PATH : " + _tex_path() + "). Installez TeX Live (macOS : brew install --cask mactex-no-gui ; Debian/Ubuntu : sudo apt install texlive-latex-extra texlive-pictures texlive-lang-french texlive-science), puis relancez le serveur ; ou utilisez « Ouvrir dans Overleaf ».")
    if not _has_french():  # le paquet de langue manque : on compile en anglais plutôt que d'échouer
        tex = tex.replace("[french]{babel}", "[english]{babel}")
    with tempfile.TemporaryDirectory() as d:
        main = Path(d) / "main.tex"
        main.write_text(tex, encoding="utf-8")
        # Mode « paranoïaque » de TeX : pas de lecture hors du dossier de travail (\input{/etc/passwd}), pas d'écriture ailleurs, pas de shell.
        env = {**os.environ, "PATH": _tex_path(), "openin_any": "p", "openout_any": "p", "shell_escape": "f"}
        cmd = [pdflatex, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "main.tex"]
        with _slots:
            for _ in range(2):  # 2 passes : table des matières et références
                try:
                    run = subprocess.run(cmd, cwd=d, env=env, capture_output=True, timeout=90)
                except subprocess.TimeoutExpired:
                    raise HTTPException(422, "La compilation LaTeX a dépassé 90 secondes.")
                if run.returncode != 0:
                    log = (Path(d) / "main.log").read_text(errors="replace") if (Path(d) / "main.log").exists() else run.stdout.decode(errors="replace")
                    raise HTTPException(422, _errors(log))
        pdf = Path(d) / "main.pdf"
        if not pdf.exists():
            raise HTTPException(422, "La compilation n'a produit aucun PDF.")
        return pdf.read_bytes()


@router.post("/pdf")
def export_pdf(body: PdfIn):
    """Compile du LaTeX avec pdflatex et renvoie le PDF."""
    pdf = compile_pdf(body.tex)
    name = re.sub(r"[^\w.-]+", "_", body.name)[:80] or "note"
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}.pdf"'})