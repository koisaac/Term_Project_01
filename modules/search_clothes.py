
from modules.search_products import search_products




def search_clothes(search_key_words, origin_image, limit=20):
    results = []
    for item in search_key_words:
        category = item["category"]
        queries = item["queries"]
        for query in queries:
            products = search_products(query, origin_image, limit)
            results.append({
                "category": category,
                "query": query,
                "products": products
            })
    return results
