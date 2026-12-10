"""Create Korean and English shopping keywords from clothing attributes."""

KO = {
    "jacket": "재킷", "coat": "코트", "t-shirt": "티셔츠", "shirt": "셔츠",
    "blouse": "블라우스", "hoodie": "후드티", "sweater": "스웨터",
    "sweatshirt": "맨투맨", "cardigan": "카디건", "vest": "조끼",
    "jeans": "청바지", "trousers": "바지", "shorts": "반바지", "skirt": "스커트",
    "dress": "원피스", "jumpsuit": "점프수트",
    "black": "검은색", "white": "흰색", "gray": "회색", "brown": "갈색",
    "beige": "베이지", "red": "빨간색", "blue": "파란색", "navy": "네이비",
    "green": "초록색", "yellow": "노란색", "pink": "분홍색", "purple": "보라색",
    "orange": "주황색", "multicolor": "멀티컬러",
    "leather": "가죽", "denim": "데님", "cotton": "면", "wool": "울",
    "polyester": "폴리에스터", "nylon": "나일론", "linen": "린넨",
    "silk": "실크", "suede": "스웨이드", "fleece": "플리스", "velvet": "벨벳",
    "knit": "니트",
    "solid": "무지", "striped": "스트라이프", "checkered": "체크",
    "floral": "꽃무늬", "graphic": "그래픽", "camouflage": "카모플라주",
    "polka dot": "도트", "animal print": "애니멀 프린트", "color block": "컬러 블록",
    "oversized": "오버핏", "regular": "레귤러핏", "slim": "슬림핏", "relaxed": "루즈핏",
    "casual": "캐주얼", "formal": "포멀", "streetwear": "스트릿", "vintage": "빈티지",
    "minimalist": "미니멀", "sportswear": "스포츠", "workwear": "워크웨어", "grunge": "그런지",
}


# Additional labels and categories used by the current web interface.
KO.update({
    "blazer": "블레이저", "parka": "파카", "bomber jacket": "항공 점퍼",
    "tank top": "민소매", "polo shirt": "폴로 셔츠", "leggings": "레깅스",
    "sneakers": "운동화", "boots": "부츠", "sandals": "샌들",
    "handbag": "핸드백", "hat": "모자", "belt": "벨트", "scarf": "스카프",
    "wide leg": "와이드핏", "straight leg": "일자핏", "skinny": "스키니",
    "flared": "부츠컷", "tapered": "테이퍼드", "washed": "워싱",
    "distressed": "디스트로이드", "raw denim": "생지",
    "tops": "상의", "bottoms": "하의", "outerwear": "아우터",
    "dresses": "원피스", "shoes": "신발", "accessories": "액세서리",
})

GROUPS = {
    "tops": {"top", "tops", "t-shirt", "shirt", "blouse", "hoodie", "sweater",
             "sweatshirt", "cardigan", "vest", "tank top", "polo shirt"},
    "bottoms": {"bottoms", "jeans", "trousers", "pants", "shorts", "skirt", "leggings"},
    "outerwear": {"outerwear", "jacket", "coat", "blazer", "parka", "bomber jacket"},
    "dresses": {"dresses", "dress", "jumpsuit"},
    "shoes": {"shoes", "sneakers", "boots", "sandals"},
    "accessories": {"accessories", "handbag", "bag", "hat", "belt", "scarf"},
}


def category_group(category):
    for group, labels in GROUPS.items():
        if category in labels:
            return group
    return "other"


def clean(value):
    if not isinstance(value, str):
        return ""
    value = " ".join(value.lower().split())
    return "" if value in {"", "unknown", "n/a", "none", "unsure"} else value


def _queries(item, languages):
    category = clean(item.get("category"))
    if not category:
        return []

    # Keep useful shopping attributes; avoid redundant or weak terms.
    words = []
    for key in ("color", "fit", "wash", "material", "pattern", "leg_shape", "category"):
        value = clean(item.get(key))
        if not value:
            continue
        if (key, value) in {("pattern", "solid"), ("fit", "regular"),
                            ("wash", "uniform wash")}:
            continue
        if key == "fit" and clean(item.get("leg_shape")):
            continue
        if key == "material" and category == "jeans" and value == "denim":
            continue
        if key == "material" and clean(item.get("wash")) == "raw denim" and value == "denim":
            continue
        if value not in words:
            words.append(value)

    queries = []
    for lang in languages:
        if lang == "ko":
            query = " ".join(KO.get(word, word) for word in words)
        elif lang == "en":
            query = " ".join(words)
        else:
            raise ValueError("languages must contain only 'ko' or 'en'")
        if query not in queries:
            queries.append(query)
    return queries


def make_keyword(features, languages=("ko", "en")):
    """Return grouped queries compatible with search_clothes(List[dict]).

    Each item has a UI category and a list of shopping query strings.
    Use languages=("en",) for the existing US Google Shopping search.
    """
    if not isinstance(features, list):
        raise TypeError("features must be a list of dictionaries")
    if isinstance(languages, str):
        languages = (languages,)
    if not languages or any(lang not in {"ko", "en"} for lang in languages):
        raise ValueError("languages must contain only 'ko' or 'en'")

    grouped = {}
    for item in features:
        if not isinstance(item, dict):
            raise TypeError("each feature item must be a dictionary")
        queries = _queries(item, languages)
        if not queries:
            continue
        group = category_group(clean(item.get("category")))
        existing = grouped.setdefault(group, [])
        for query in queries:
            if query not in existing:
                existing.append(query)

    return [{"category": group, "queries": queries}
            for group, queries in grouped.items()]


def make_keyword_list(features, languages=("ko", "en")):
    """Return the original README's flat List[str] format."""
    groups = make_keyword(features, languages)
    return list(dict.fromkeys(query for group in groups for query in group["queries"]))
