from flask import Blueprint

contracts = Blueprint('contracts', __name__, url_prefix='/api/contracts')

from . import routes
