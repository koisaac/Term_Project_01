"""Validate uploaded photos and return groups of visually similar products."""

from flask import Blueprint, jsonify, request
from modules.search_clothes import search_clothes
from modules.make_keyword import make_keyword
from modules.image_process import extract_features
from modules.crop_clothes import crop_clothes
from PIL import Image, UnidentifiedImageError


api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/search', methods=['GET', 'POST'])
def search():

    if request.method == 'GET':
        # This legacy test path still lacks the inputs required by the search helpers.
        query_data = make_keyword()
        search_results = search_clothes(query_data)
        return jsonify({"groups": search_results}), 200
    elif request.method == 'POST':
        file = request.files.get("image")

        if file is None:
            return jsonify({
                "error": "No image uploaded"
            }), 400

        # Validate the image format and pixel count before decoding it to RGB.
        try:
            with Image.open(file.stream) as uploaded:
                if uploaded.format not in {'JPEG', 'PNG', 'WEBP'}:
                    return jsonify(error='Unsupported image format.'), 400
                if uploaded.width * uploaded.height > 25_000_000:
                    return jsonify(error='The image resolution is too high.'), 400
                image = uploaded.convert('RGB')
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
            return jsonify(error='Invalid image file.'), 400

        # Segment the outfit with SegFormer, then extract attributes with FashionCLIP.
        crop_images = crop_clothes(image)

        print("Extracting features from the uploaded image...")
        features = extract_features(crop_images)
        print("features extracted:", features)
        groups = []

        # Build shopping queries and rank product candidates using the garment crops.
        print("Generating search queries from features...")
        query_data = make_keyword(features)

        search_results = search_clothes(query_data,crop_images)
        return jsonify({"groups": search_results}), 200

