from flask import jsonify, request, render_template
from . import errors
from app.utils.logger import logging

def wants_json_response():
    """判断客户端是否期望返回 JSON"""
    return request.accept_mimetypes['application/json'] >= \
           request.accept_mimetypes['text/html']

@errors.app_errorhandler(400)
def bad_request_error(error):
    if wants_json_response():
        return jsonify({'error': 'Bad Request', 'message': str(error.description)}), 400
    return render_template('base.html', error_message="无效的请求 (400)"), 400

@errors.app_errorhandler(401)
def unauthorized_error(error):
    if wants_json_response():
        return jsonify({'error': 'Unauthorized', 'message': '请先登录'}), 401
    return render_template('login.html', error_message="请先登录"), 401

@errors.app_errorhandler(403)
def forbidden_error(error):
    if wants_json_response():
        return jsonify({'error': 'Forbidden', 'message': '没有访问权限'}), 403
    return render_template('base.html', error_message="没有访问权限 (403)"), 403

@errors.app_errorhandler(404)
def not_found_error(error):
    if wants_json_response():
        return jsonify({'error': 'Not Found', 'message': '资源未找到'}), 404
    return render_template('base.html', error_message="页面或资源未找到 (404)"), 404

@errors.app_errorhandler(500)
def internal_error(error):
    from app.extensions import db
    db.session.rollback()
    logging.getLogger(__name__).error(f"Server Error: {error}")
    if wants_json_response():
        return jsonify({'error': 'Internal Server Error', 'message': '服务器内部错误'}), 500
    return render_template('base.html', error_message="服务器内部错误 (500)"), 500
