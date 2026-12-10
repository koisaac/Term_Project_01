from flask import Blueprint, jsonify, request
from modules.search.search_clothes import search_clothes
from modules.make_keyword.make_dumy import make_dumy
from PIL import Image, UnidentifiedImageError


api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/search', methods=['GET', 'POST'])
def search():

    if request.method == 'GET':
        query_data = make_dumy()  # Get the dummy query data
        search_results = search_clothes(query_data)  # Perform the search using the dummy data
        return jsonify({"groups": search_results}), 200
    elif request.method == 'POST':
        file = request.files.get("image")

        if file is None:
            return jsonify({
                "error": "No image uploaded"
            }), 400

        try:
            with Image.open(file.stream) as uploaded:
                if uploaded.format not in {'JPEG', 'PNG', 'WEBP'}:
                    return jsonify(error='Unsupported image format.'), 400
                if uploaded.width * uploaded.height > 25_000_000:
                    return jsonify(error='The image resolution is too high.'), 400
                image = uploaded.convert('RGB')
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
            return jsonify(error='Invalid image file.'), 400


        
        groups = []


        query_data = make_dumy()  # Get the dummy query data
        search_results = search_clothes(query_data)  # Perform the search using the dummy data
        return jsonify({"groups": search_results}), 200

