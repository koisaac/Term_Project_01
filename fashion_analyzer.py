import argparse
import json

import torch
from PIL import Image, ImageOps
from transformers import CLIPModel, CLIPProcessor

MODEL_ID = "patrickjohncyh/fashion-clip"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Load the pretrained model once.
processor = CLIPProcessor.from_pretrained(MODEL_ID)
model = CLIPModel.from_pretrained(MODEL_ID).to(DEVICE)
model.eval()

# Candidate labels for each attribute.
LABELS = {
    "category": ["jacket", "coat", "t-shirt", "shirt", "hoodie",
                 "sweater", "sweatshirt", "cardigan", "vest", "jeans",
                 "trousers", "shorts", "skirt", "dress"],
    "color": ["black", "white", "gray", "brown", "beige", "red",
              "blue", "green", "yellow", "pink", "purple", "orange",
              "navy", "multicolor"],
    "material": ["leather", "denim", "cotton", "wool", "polyester",
                 "nylon", "linen", "silk", "suede", "fleece"],
    "pattern": ["solid", "striped", "checkered", "floral", "graphic",
                "camouflage", "polka dot", "animal print"],
    "fit": ["oversized", "regular", "slim", "relaxed"],
}


def predict(image, labels, prompts):
    # Compare the image with each text prompt.
    inputs = processor(text=prompts, images=image,
                       return_tensors="pt", padding=True).to(DEVICE)
    with torch.inference_mode():
        logits = model(**inputs).logits_per_image[0]
    return labels[logits.argmax().item()]


def analyze_image(image_path):
    with Image.open(image_path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")

    # Identify the garment category first.
    categories = LABELS["category"]
    category = predict(image, categories,
                       [f"a product photo of {x}" for x in categories])
    result = {"category": category}

    # Use the predicted category as context for other attributes.
    templates = {
        "color": f"a photo of {category} in {{}} color",
        "material": f"a photo of {category} made of {{}}",
        "pattern": f"a photo of {category} with a {{}} pattern",
        "fit": f"a photo of {category} with {{}} fit",
    }
    for key, template in templates.items():
        labels = LABELS[key]
        prompts = [template.format(x) for x in labels]
        if key == "pattern":
            prompts[labels.index("solid")] = f"a photo of plain solid-color {category} with no pattern"
        result[key] = predict(image, labels, prompts)

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze clothing with FashionCLIP")
    parser.add_argument("image", help="Path to a clothing image")
    args = parser.parse_args()
    result = analyze_image(args.image)
    print(json.dumps(result, indent=4, ensure_ascii=False))
