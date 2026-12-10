import os
from dotenv import load_dotenv
from modules.search.search_products import search_products

load_dotenv()

API_KEY = os.getenv("SERPAPI_KEY")





DUMMY_SEARCH_KEY_WORD = [
    {
        "category": "tops",
        "queries": [
            "oversized black graphic t-shirt",
        ]
    },
    {
        "category": "bottoms",
        "queries": [
            "washed blue wide leg jeans",
        ]
    }
]

def search_clothes():