"""FashionCLIP clothing attributes and image similarity."""
from functools import lru_cache
from io import BytesIO

import torch
from PIL import Image, ImageOps
from torch.nn.functional import normalize

MODEL_ID = "patrickjohncyh/fashion-clip"

LABELS = {
    "category": ["jacket", "coat", "t-shirt", "shirt", "blouse", "hoodie",
                 "sweater", "sweatshirt", "cardigan", "vest", "jeans",
                 "trousers", "shorts", "skirt", "dress", "jumpsuit", "blazer",
                 "parka", "bomber jacket", "tank top", "polo shirt", "leggings",
                 "sneakers", "boots", "sandals", "handbag", "hat", "belt", "scarf"],
    "color": ["black", "white", "gray", "brown", "beige", "red", "blue",
              "navy", "green", "yellow", "pink", "purple", "orange", "multicolor"],
    "material": ["leather", "denim", "cotton", "wool", "polyester", "nylon",
                 "linen", "silk", "suede", "fleece", "velvet", "knit"],
    "pattern": ["solid", "striped", "checkered", "floral", "graphic",
                "camouflage", "polka dot", "animal print", "color block"],
    "fit": ["oversized", "regular", "slim", "relaxed"],
    "leg_shape": ["wide leg", "straight leg", "skinny", "flared", "tapered"],
    "wash": ["washed", "distressed", "raw denim", "uniform wash"],
    "style": ["casual", "formal", "streetwear", "vintage", "minimalist",
              "sportswear", "workwear", "grunge"],
    "sleeve_length": ["sleeveless", "short sleeve", "long sleeve", "three-quarter sleeve"],
    "neckline": ["crew neck", "v-neck", "turtleneck", "collared", "hooded", "scoop neck"],
    "garment_length": ["cropped", "waist length", "hip length", "knee length", "ankle length"],
    "closure": ["zipper", "buttons", "open front", "pullover"],
}

TOPS = {"jacket", "coat", "t-shirt", "shirt", "blouse", "hoodie", "sweater",
        "sweatshirt", "cardigan", "vest", "dress", "jumpsuit", "blazer",
        "parka", "bomber jacket", "tank top", "polo shirt"}
BOTTOMS = {"jeans", "trousers", "shorts", "skirt", "leggings"}
CLOTHES = TOPS | BOTTOMS


# Load once, only when the model is needed.
@lru_cache(maxsize=1)
def load_model():
    from transformers import CLIPModel, CLIPProcessor
    device = "cuda" if torch.cuda.is_available() else "cpu"
    processor = CLIPProcessor.from_pretrained(MODEL_ID)
    model = CLIPModel.from_pretrained(MODEL_ID).to(device).eval()
    return model, processor, device


def open_image(source):
    """Accept a path, PIL image, bytes, or uploaded file object."""
    if isinstance(source, Image.Image):
        return ImageOps.exif_transpose(source).convert("RGB")
    if isinstance(source, (bytes, bytearray)):
        source = BytesIO(source)
    position = None
    if hasattr(source, "seek") and hasattr(source, "tell"):
        position = source.tell()
        source.seek(0)
    try:
        # Do not close an upload owned by Flask or another caller.
        if position is not None:
            with Image.open(BytesIO(source.read())) as image:
                return ImageOps.exif_transpose(image).convert("RGB")
        with Image.open(source) as image:
            return ImageOps.exif_transpose(image).convert("RGB")
    finally:
        if position is not None:
            source.seek(position)


# Convert an image into a normalized feature vector.
@torch.inference_mode()
def image_embedding(source):
    model, processor, device = load_model()
    image = open_image(source)
    inputs = processor(images=image, return_tensors="pt").to(device)
    features = model.get_image_features(pixel_values=inputs["pixel_values"])
    if not isinstance(features, torch.Tensor):
        features = features.pooler_output
    return normalize(features.float(), dim=-1)[0]


# Cache text vectors so repeated searches are faster.
@lru_cache(maxsize=128)
@torch.inference_mode()
def text_embeddings(prompts):
    model, processor, device = load_model()
    inputs = processor(text=list(prompts), padding=True, truncation=True,
                       return_tensors="pt").to(device)
    features = model.get_text_features(**inputs)
    if not isinstance(features, torch.Tensor):
        features = features.pooler_output
    return normalize(features.float(), dim=-1)


def choose(vector, labels, prompts):
    scores = text_embeddings(tuple(prompts)) @ vector
    return labels[scores.argmax().item()]


def _extract_one(image):
    """Classify one garment image using predefined text labels."""
    vector = image_embedding(image)
    categories = LABELS["category"]
    category = choose(vector, categories,
                      [f"a fashion product photo of {x}" for x in categories])
    result = {"category": category}

    templates = {
        "color": f"a photo of a {{}} {category}",
        "material": f"a photo of a {category} made of {{}}",
        "pattern": f"a photo of a {category} with a {{}} pattern",
        "style": f"a photo of a {category} in {{}} fashion style",
    }
    if category in CLOTHES:
        templates["fit"] = f"a photo of {category} with a {{}} fit"
    if category in {"jeans", "trousers", "leggings"}:
        templates["leg_shape"] = f"a photo of {{}} {category}"
    if category == "jeans":
        templates["wash"] = "a photo of jeans with a {} finish"
    if category in TOPS:
        templates["sleeve_length"] = f"a photo of a {category} with {{}}"
        templates["neckline"] = f"a photo of a {category} with a {{}} neckline"
        templates["garment_length"] = f"a photo of a {{}} {category}"
    if category in {"jacket", "coat", "cardigan", "hoodie", "shirt", "blouse", "vest", "blazer", "parka", "bomber jacket"}:
        templates["closure"] = f"a photo of a {category} with a {{}} closure"

    for key, template in templates.items():
        labels = LABELS[key]
        prompts = [template.format(x) for x in labels]
        if key == "pattern":
            prompts[0] = f"a plain solid-color {category} with no pattern"
        if key == "closure":
            prompts[2] = f"an open-front {category} without a fastener"
            prompts[3] = f"a pullover {category} without a front opening"
        result[key] = choose(vector, labels, prompts)

    return result


def extract_features(image):
    """Return List[dict]. Accept one image or a list of cropped garments.

    One image is classified as one main garment. No object detection is used.
    """
    if isinstance(image, (list, tuple)):
        return [_extract_one(item) for item in image]
    return [_extract_one(image)]


def image_similarity(image1, image2):
    """Return cosine similarity between two images as a Python float."""
    v1 = image_embedding(image1)
    v2 = image_embedding(image2)
    return float((v1 @ v2).clamp(-1, 1).item())


# Compatibility with the earlier standalone analyzer.
analyze_image = extract_features
