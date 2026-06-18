import pytest
from app import create_app
from app.extensions import db

@pytest.fixture
def app():
    """创建一个应用实例供测试使用"""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    """测试客户端"""
    return app.test_client()

@pytest.fixture
def runner(app):
    """用于测试 CLI 命令"""
    return app.test_cli_runner()
