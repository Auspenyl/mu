from flask import Blueprint

# 增加前缀，规范接口
listings = Blueprint('listings', __name__, url_prefix='/api')

from . import routes
