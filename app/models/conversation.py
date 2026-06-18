from datetime import datetime
from app.extensions import db
from sqlalchemy import UniqueConstraint


class Conversation(db.Model):
    """按房源聚合的长期会话：由 listing_id + landlord_id + tenant_id 唯一标识
    - listing_id: 对应的房源
    - landlord_id: 房东（接收者）
    - tenant_id: 发起/参与的租客（会话参与者）
    """
    __tablename__ = 'conversations'
    id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey('listings.id'), nullable=False)
    landlord_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_message_at = db.Column(db.DateTime)

    __table_args__ = (
        UniqueConstraint('listing_id', 'landlord_id', 'tenant_id', name='uq_conversation_listing_landlord_tenant'),
    )

    # 关联
    messages = db.relationship('Message', backref='conversation', lazy=True, cascade="all, delete-orphan")


class Message(db.Model):
    __tablename__ = 'messages'
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversations.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # 关联
    sender = db.relationship('User', foreign_keys=[sender_id])
