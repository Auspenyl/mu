def test_app_is_testing(app):
    """测试应用是否在测试模式下运行"""
    assert app.config['TESTING'] is True

def test_health_check(client):
    """测试健康检查接口"""
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json == {"status": "ok", "service": "smart-rental"}

def test_home_page(client):
    """测试首页"""
    response = client.get('/')
    assert response.status_code == 200
    assert b"<!DOCTYPE html>" in response.data or b"<html" in response.data
