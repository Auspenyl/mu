from flask import Blueprint

appointments = Blueprint('appointments', __name__, url_prefix='/api/appointments')

from . import routes
