from flask import Blueprint, jsonify, request
from modules.search.search_clothes import search_clothes
from modules.make_keyword.make_dumy import make_dumy

api_bp = Blueprint('api', __name__, url_prefix='/api')


@api_bp.route('/search', methods=['GET'])
def search():
    query_data = make_dumy()  # Get the dummy query data

    return jsonify(search_clothes(query_data)), 200