import logging
import os
from logging.handlers import RotatingFileHandler


def setup_logger(app):
    """配置全局日志"""
    if not os.path.exists('logs'):
        os.mkdir('logs')
        
    # 设置日志格式
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    )
    
    # 文件日志处理：单个文件最大 10MB，最多保留 10 个备份
    file_handler = RotatingFileHandler(
        'logs/smart_rental.log', maxBytes=10240000, backupCount=10
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)
    
    # 终端日志处理
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)

    # 注册到 app（避免重复添加处理器导致日志重复输出）
    has_rotating = any(isinstance(h, RotatingFileHandler) for h in app.logger.handlers)
    has_stream = any(isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler) for h in app.logger.handlers)

    if not app.debug and not has_rotating:
        app.logger.addHandler(file_handler)
    if not has_stream:
        app.logger.addHandler(console_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('Smart Rental startup')
