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

if __name__ == "__main__":
    print(searchGoogleScholar("LLM"))