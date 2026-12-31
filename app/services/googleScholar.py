from dotenv import load_dotenv
import os
import requests

load_dotenv()

def searchGoogleScholar(q, hl="fr", as_ylo = 2022, num=20, start=0):
    
    params = {
        "engine": "google_scholar",
        "q": q,
        "hl": hl,
        "as_ylo": as_ylo,      # année min (optionnel)
        "num": num,           # résultats par page (max 20)
        "start": start,          # pagination
        "api_key": os.getenv("serApiToken"),
    }

    r = requests.get("https://serpapi.com/search.json", params=params)
    data = r.json()

    # for res in data.get("organic_results", []):
    #     print(res["title"])
    #     print(res.get("link"))
    #     print(res.get("publication_info", {}).get("summary"))
    #     print(res.get("inline_links", {}).get("cited_by", {}).get("total"))
    #     print("---")

    return data.get("organic_results", [])

def getSerpApiCredits():
    """Crédits SerpApi utilisés ce mois-ci et restants. Cet appel ne consomme pas de crédit."""
    try:
        r = requests.get("https://serpapi.com/account.json", params={"api_key": os.getenv("serApiToken")}, timeout=10)
        r.raise_for_status()
        account = r.json()
        return {"credits_used": account["this_month_usage"], "credits_left": account["total_searches_left"]}
    except (requests.RequestException, KeyError, ValueError):
        # Le message d'origine contient l'URL, donc la clé d'API : on ne le propage pas
        raise RuntimeError("SerpApi n'a pas renvoyé le nombre de crédits (clé invalide ou service injoignable)") from None

if __name__ == "__main__":
    print(searchGoogleScholar("LLM"))