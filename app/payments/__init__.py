from flask import Blueprint

payments = Blueprint('payments', __name__, url_prefix='/api/payments')

from . import routes
