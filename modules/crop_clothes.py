"""Extract visible upper and lower garments using a pretrained SegFormer."""
import argparse
from functools import lru_cache
from pathlib import Path
from io import BytesIO

import torch
from PIL import Image, ImageOps

MODEL_ID = "mattmdjaga/segformer_b2_clothes"


@lru_cache(maxsize=1)
def load_model():
    from transformers import AutoImageProcessor, AutoModelForSemanticSegmentation

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    processor = AutoImageProcessor.from_pretrained(MODEL_ID)
    model = AutoModelForSemanticSegmentation.from_pretrained(MODEL_ID)
    model = model.to(device).eval()
    return processor, model, device


def open_image(source):
    # Accept Flask PIL images, file paths, bytes or file objects.
    if isinstance(source, Image.Image):
        return ImageOps.exif_transpose(source).convert("RGB")
    if isinstance(source, (bytes, bytearray)):
        source = BytesIO(source)
    with Image.open(source) as image:
        return ImageOps.exif_transpose(image).convert("RGB")


def get_segmentation(image):
    processor, model, device = load_model()
    inputs = processor(images=image, return_tensors="pt")
    inputs = {key: value.to(device) for key, value in inputs.items()}
    # Limit the logit map size to avoid high memory use on large photos.
    width, height = image.size
    scale = min(1.0, 1024 / max(width, height))
    size = (max(1, round(height * scale)), max(1, round(width * scale)))

    with torch.inference_mode():
        logits = model(**inputs).logits
        logits = torch.nn.functional.interpolate(
            logits, size=size, mode="bilinear", align_corners=False
        )
        labels = logits.argmax(dim=1)[0].to(torch.uint8).cpu().numpy()

    return Image.fromarray(labels).resize(image.size, Image.Resampling.NEAREST)


def crop_from_segmentation(image, segmentation, remove_background=True,
                           min_area=0.005, include_dress=False):
    """Return a list of garment crops that meet the minimum mask area."""
    if not 0 <= min_area <= 1:
        raise ValueError("min_area must be between 0 and 1")
    if segmentation.size != image.size or segmentation.mode != "L":
        raise ValueError("Expected an L-mode label image matching the source size")

    # SegFormer class IDs: upper clothes=4, skirt=5, pants=6, dress=7.
    groups = {"tops": (4,), "bottoms": (5, 6)}
    if include_dress:
        groups["dresses"] = (7,)

    result = []
    width, height = image.size
    for category, ids in groups.items():
        # Make a binary mask for each clothing group.
        mask = segmentation.point([255 if i in ids else 0 for i in range(256)])
        area = mask.histogram()[255]
        box = mask.getbbox()
        if box is None or area < width * height * min_area:
            continue

        cropped = image.crop(box)
        if remove_background:
            white = Image.new("RGB", cropped.size, "white")
            cropped = Image.composite(cropped, white, mask.crop(box))
        result.append(cropped)

    return result


def crop_clothes(source, remove_background=True, min_area=0.005,
                 include_dress=False):
    """Segment a photo of one person and return the detected garments as RGB images.

    The source can be a path, a PIL image, bytes, or a file object.
    Detected tops come first, followed by bottoms and any enabled dress crop.
    """
    image = open_image(source)
    segmentation = get_segmentation(image)
    return crop_from_segmentation(image, segmentation, remove_background,
                                  min_area, include_dress)

