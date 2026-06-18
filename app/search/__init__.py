from flask import Blueprint

search = Blueprint('search', __name__, url_prefix='/api')

from . import routes
