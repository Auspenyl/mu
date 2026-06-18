from datetime import datetime
from app.extensions import db

class Post(db.Model):
    """交流公告帖子"""
    __tablename__ = 'posts'
    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    
    # 关联 (User models will have dynamic backrefs or we can just access them)
    author = db.relationship('User', backref=db.backref('posts', lazy=True, cascade="all, delete-orphan"))
    comments = db.relationship('Comment', backref='post', lazy=True, cascade="all, delete-orphan")

class Comment(db.Model):
    """帖子评论"""
    __tablename__ = 'comments'
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('posts.id'), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    parent_comment_id = db.Column(db.Integer, db.ForeignKey('comments.id'), nullable=True)  # 被回复评论ID，仅用于显示回复对象
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关联
    author = db.relationship('User', backref=db.backref('comments', lazy=True, cascade="all, delete-orphan"))
    # 自关联仅用于读取回复对象，不做级联删除，保证每条评论都是独立记录
    parent_comment = db.relationship('Comment', remote_side=[id], backref='child_references', foreign_keys=[parent_comment_id])
