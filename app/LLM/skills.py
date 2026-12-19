from pathlib import Path
from ..services.terminal import ROOT_DIR

SQL_DIR = (ROOT_DIR / "skills").resolve()

dossier = Path("mon_dossier")

for fichier in dossier.iterdir():
    if fichier.is_file():
        contenu = fichier.read_text(encoding="utf-8")
        print(fichier.name, len(contenu))