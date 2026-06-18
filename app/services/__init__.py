from flask import Blueprint

services = Blueprint('services', __name__, url_prefix='/api/services')

from . import routes
