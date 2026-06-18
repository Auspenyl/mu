"""插入一条风格较真实的社区帖子，并验证社区首页与详情页能正常渲染该帖子。

使用方法:
    python scripts/insert_realistic_post.py

脚本会选择一个合适的作者（优先 landlord 或 admin），插入帖子，并用 Flask 测试客户端检查页面。
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app
from app.extensions import db
from app.models import User, Post, Comment

app = create_app('development')

TEST_TITLE = '小区活动：端午拼粽子与邻里联谊 — 欢迎报名！'
TEST_CONTENT = (
    '亲爱的邻居们，\n\n'
    '这个端午节我们计划在小区中心花园举行一次「端午拼粽子 + 邻里联谊」活动，时间定于本周六下午 15:00-18:00。' 
    '活动由社区志愿者组织，欢迎带上家人和孩子一起来参加；我们会准备糯米、粽叶，欢迎愿意带点家乡风味食材或饮料的邻居自发分享。\n\n'
    '活动亮点：\n'
    '- 现场教学包粽子（不需要经验）\n'
    '- 邻里小游戏（小礼品）\n'
    '- 便民信息角：有房屋维修、搬家与家政推荐\n\n'
    '报名方式：请在本帖下方留言「我来/人数/联系方式（可选）」；如需协助可私信社区管理员或致电 138-0000-0000。\n\n'
    '注：如遇雨天将改期并另行通知。期待见到更多邻居一起参与，让我们的社区更有温度！\n\n'
    '#邻里活动 #端午 #社区关怀'
)

# 预置几条示例评论以营造氛围
EXAMPLE_COMMENTS = [
    '我来！两位大人一位小朋友。',
    '太好了，愿意带自家秘制豆沙，期待。',
    '请问有素食选项吗？',
]


def run():
    with app.app_context():
        # 选择作者：优先 landlord 或 admin
        author = User.query.filter(User.role.in_(['landlord', 'admin'])).first() or User.query.first()
        if not author:
            print('❌ 未找到任何用户，无法插入帖子')
            return 1

        # 插入帖子
        post = Post(title=TEST_TITLE, content=TEST_CONTENT, author_id=author.id)
        db.session.add(post)
        db.session.commit()
        print(f'✅ 已插入帖子 id={post.id} title="{post.title}" author_id={post.author_id} (author: {author.username})')

        # 插入几条示例评论
        for c in EXAMPLE_COMMENTS:
            comment = Comment(post_id=post.id, author_id=author.id, content=c)
            db.session.add(comment)
        db.session.commit()
        print(f'✅ 已插入 {len(EXAMPLE_COMMENTS)} 条示例评论')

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
            contains = '端午拼粽子' in body and '我来！' in body
            print(f'  详情页包含内容片段与示例评论: {contains}')
        else:
            print('  无法获取帖子详情')

        return 0


if __name__ == '__main__':
    sys.exit(run())
