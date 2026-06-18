from datetime import datetime
from app.extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(32), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='tenant')  # admin, landlord, tenant
    real_name = db.Column(db.String(50), nullable=False)  # 真实姓名 必填
    phone = db.Column(db.String(20), unique=True, nullable=False)  # 手机号 必填
    email = db.Column(db.String(120), unique=True, nullable=True)
    avatar = db.Column(db.String(255), nullable=True)  # 用户头像路径或URL
    gender = db.Column(db.String(10), nullable=False)  # 性别: 男, 女 必填
    id_card = db.Column(db.String(20), nullable=False)  # 身份证号 必填
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # 关联
    listings = db.relationship('Listing', backref='landlord', lazy=True, foreign_keys='Listing.landlord_id')
    appointments = db.relationship('Appointment', backref='tenant', lazy=True)
    # contracts_as_tenant 和 contracts_as_landlord 在 Contract 模型中定义
    favorites = db.relationship('Favorite', backref='user', lazy=True, cascade="all, delete-orphan")
    reviews = db.relationship('Review', backref='tenant', lazy=True, cascade="all, delete-orphan")

    def set_password(self, password: str):
        """设置密码"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """验证密码"""
        return check_password_hash(self.password_hash, password)
