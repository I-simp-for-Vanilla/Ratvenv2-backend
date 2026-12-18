import os

MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")  # ← ton modèle

BASE_PROMPT = "Tu es l'assistant de Ratven, un gestionnaire de bases MySQL. Réponds en français, en markdown."
SKILL_PROMPTS = {
    "sql": "Écris des requêtes MySQL correctes et commente-les brièvement.",
    "expliquer": "Explique pas à pas, de façon pédagogique.",
    "optimiser": "Propose des optimisations (index, réécriture) et justifie-les.",
    "resumer": "Fais un résumé court et structuré.",
    "schema": "Décris la structure, les clés et les relations entre les tables.",
    "nettoyer": "Repère doublons, valeurs manquantes et incohérences, puis propose des requêtes de correction.",
}


class sql_files:
    def __init__(self):
        pass

    def read(self):
        return ""


def describe_table(name):
    return ""


def source_context(source_id: str) -> str:
    """À brancher : renvoie le schéma + quelques lignes pour une table, ou le contenu d'un fichier."""
    kind, _, name = source_id.partition(":")
    if kind == "file":
        return f"### Fichier {name}\n{sql_files.read(name)}"      # ← ton service sql_files
    if kind == "table":
        return f"### Table {name}\n{describe_table(name)}"        # ← SHOW CREATE TABLE + SELECT … LIMIT 5
    return ""


def build_system(skill: str | None, sources: list[str]) -> str:
    parts = [BASE_PROMPT, SKILL_PROMPTS.get(skill or "", "")]
    if sources:
        parts.append("Contexte fourni par l'utilisateur :\n" + "\n\n".join(source_context(s) for s in sources))
    return "\n\n".join(p for p in parts if p)


def create_payload(body):
    print(build_system(body.skill, body.sources))
    return {
        "model": MODEL,
        "stream": True,
        "messages": [{"role": "system", "content": build_system(body.skill, body.sources)}, *[m.model_dump() for m in body.messages]],
        "options": {"num_ctx": 8192, "temperature": 0.2},  # voir la remarque ci-dessous
        "keep_alive": "10m",     # garde le modèle chargé en RAM après la requête
        "think": False, 
    }