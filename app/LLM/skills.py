from pathlib import Path
import os
from ..services.terminal import ROOT_DIR
from mysql.connector import Error

SQL_DIR = (ROOT_DIR / "skills").resolve()

class QueryError(Exception):
    """Erreur renvoyée par MySQL, à transformer en réponse HTTP par le router."""

# dossier = Path("mon_dossier")

# for fichier in dossier.iterdir():
#     if fichier.is_file():
#         contenu = fichier.read_text(encoding="utf-8")
#         print(fichier.name, len(contenu))


# SKILLS = [
#     { id: 'sql', icon: 'database-gear', label: 'Générer du SQL', description: 'Écrire une requête à partir d’une description' },
#     { id: 'expliquer', icon: 'lightbulb', label: 'Expliquer', description: 'Expliquer une requête ou un résultat' },
#     { id: 'optimiser', icon: 'lightning-charge', label: 'Optimiser', description: 'Améliorer les performances d’une requête' },
#     { id: 'resumer', icon: 'card-text', label: 'Résumer', description: 'Résumer une table ou un fichier' },
#     { id: 'schema', icon: 'diagram-3', label: 'Schéma', description: 'Décrire la structure et les relations' },
#     { id: 'nettoyer', icon: 'magic', label: 'Nettoyer les données', description: 'Repérer doublons et valeurs manquantes' },
# ]

def loadSkill(filename: str) -> str:
    res = ""
    with open(f"terminal-sandbox/skills/{filename}.md") as f:
        res = f.read()
    return res

def isSkill(filename: str) -> bool:
    return filename.endswith(".md")

def getSkills(conn) -> list[str]:
    sql = "SELECT id, icon, label, description FROM Ratven.skills;"
    cur = conn.cursor(dictionary=True)

    try:

        cur.execute(sql)

        # Requête qui renvoie des lignes : SELECT, SHOW, DESCRIBE, EXPLAIN...
        return cur.fetchall()
    except Error as e:
        conn.rollback()
        raise QueryError(str(e)) from e
    finally:
        cur.close()
    path = "terminal-sandbox/skills"
    dir_list = os.listdir(path)
    return list(filter(isSkill, dir_list))