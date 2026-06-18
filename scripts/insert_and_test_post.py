"""在数据库插入一条社区公告并使用 Flask 测试客户端验证页面和详情接口。"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app
from app.extensions import db
from app.models import User, Post

app = create_app('development')

TEST_TITLE = '【自动化测试】社区公告 - 请忽略'
TEST_CONTENT = '这是一条由自动化脚本插入的测试公告，用于验证社区功能。'


def run():
    with app.app_context():
        # 选择一个作者：优先 admin，其次第一个用户
        author = User.query.filter_by(role='admin').first() or User.query.first()
        if not author:
            print('❌ 未找到任何用户，无法插入帖子')
            return 1

        # 插入帖子
        post = Post(title=TEST_TITLE, content=TEST_CONTENT, author_id=author.id)
        db.session.add(post)
        db.session.commit()
        print(f'✅ 已插入帖子 id={post.id} title="{post.title}" author_id={post.author_id}')

        # 使用测试客户端访问社区首页和帖子详情
        client = app.test_client()
        idx_resp = client.get('/community/')
        print(f'GET /community/ -> status {idx_resp.status_code}')
        if idx_resp.status_code == 200:
            body = idx_resp.get_data(as_text=True)
            found = TEST_TITLE in body
            print(f'  首页包含新帖标题: {found}')
        else:
            print('  无法获取社区首页')

        detail_resp = client.get(f'/community/post/{post.id}')
        print(f'GET /community/post/{post.id} -> status {detail_resp.status_code}')
        if detail_resp.status_code == 200:
            body = detail_resp.get_data(as_text=True)
            contains = TEST_CONTENT in body
            print(f'  详情页包含内容片段: {contains}')
        else:
            print('  无法获取帖子详情')

        return 0

if __name__ == '__main__':
    sys.exit(run())
