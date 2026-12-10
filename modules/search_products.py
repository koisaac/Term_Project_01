import os
from dotenv import load_dotenv
import requests
from PIL import Image, UnidentifiedImageError
import io
from .image_process import image_similarity

load_dotenv()

API_KEY = os.getenv("SERPAPI_KEY")


def search_products(query, origin_image,limit=20):

    params = {
        "engine": "google_shopping",
        "q": query,
        "hl": "en",
        "gl": "us",
        "api_key": API_KEY
    }

    response = requests.get(
        "https://serpapi.com/search.json",
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    if data.get("error"):
        raise RuntimeError(data["error"])

    products = []

    for item in data.get("shopping_results", [])[:limit]:




        
        image_url = item.get("thumbnail")
        response = requests.get(image_url, timeout=10)
        response.raise_for_status()
        img = Image.open(io.BytesIO(response.content)) 

        similarity_score = image_similarity(origin_image, img)

        products.append({
            "query" : query,
            "title": item.get("title"),
            "price": item.get("price"),
            "image_url": item.get("thumbnail"),
            "link": item.get("link") or item.get("product_link"),
            "source": item.get("source"),
            "similarity": similarity_score
        })

    return products