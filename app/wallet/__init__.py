from flask import Blueprint

wallet = Blueprint('wallet', __name__, url_prefix='/wallet')

from . import routes
