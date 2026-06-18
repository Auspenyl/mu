from datetime import datetime
from sqlalchemy.orm import synonym
from app.extensions import db

class Listing(db.Model):
    """房源信息"""
    __tablename__ = 'listings'
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(32), unique=True, nullable=False, index=True)
    landlord_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)  
    title = db.Column(db.String(100), nullable=False)      # 房源标题
    description = db.Column(db.Text, nullable=True)          # 房源描述
    rent = db.Column(db.Numeric(10, 2), nullable=False)   # 租金（元/月）
    address = db.Column(db.String(255), nullable=False)    # 详细地址
    area_name = db.Column(db.String(100), nullable=False)    # 行政区（地区名）
    property_type = db.Column(db.String(50), nullable=True)    # 户型/房屋类型
    status = db.Column(db.String(20), default='available')  # available(上架), unavailable(下架)
    
    # 扩展字段（保留兼容性，前端可选填）
    layout = db.Column(db.String(50), nullable=True)         # 房屋布局
    area_size = db.Column(db.Float, nullable=True)           # 面积（平方米）
    decoration = db.Column(db.String(50), nullable=True)     # 装修状况
    deposit = db.Column(db.Numeric(10, 2), nullable=True)    # 押金
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)

    # 代码层兼容别名，避免改动大量现有模板/接口
    price = synonym('rent')
    district = synonym('area_name')
    house_type = synonym('property_type')

    # 关联
    images = db.relationship('ListingImage', backref='listing', lazy=True, cascade="all, delete-orphan")
    favorites = db.relationship('Favorite', backref='listing', lazy=True, cascade="all, delete-orphan")
    reviews = db.relationship('Review', backref='listing', lazy=True, cascade="all, delete-orphan")

class ListingImage(db.Model):
    """房源图片/3D模型"""
    __tablename__ = 'listing_images'
    id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey('listings.id'), nullable=False)
    image_url = db.Column(db.String(255), nullable=False)  # 文件路径
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Appointment(db.Model):
    """预约看房"""
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    listing_id = db.Column(db.Integer, db.ForeignKey('listings.id'), nullable=False)
    appointment_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='pending') # pending, confirmed, cancelled, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Contract(db.Model):
    """租赁合同"""
    __tablename__ = 'contracts'
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(32), unique=True, nullable=False, index=True)  # 合同编号：2029000001
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    landlord_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    listing_id = db.Column(db.Integer, db.ForeignKey('listings.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    rent_amount = db.Column(db.Numeric(10, 2), nullable=False)
    deposit_amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), default='pending_tenant') # pending_landlord, pending_tenant, active, expired, terminated, termination_pending
    landlord_signature = db.Column(db.String(50))  # 房东电子签名
    tenant_signature = db.Column(db.String(50))    # 租客电子签名
    signed_at = db.Column(db.DateTime)  # 签署时间
    contract_file_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 终止申请相关字段
    termination_requester_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 申请终止的用户ID
    termination_reason = db.Column(db.Text, nullable=True)  # 终止理由
    termination_request_at = db.Column(db.DateTime, nullable=True)  # 申请时间
    termination_admin_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 处理的管理员ID
    termination_admin_reason = db.Column(db.Text, nullable=True)  # 管理员处理理由
    termination_processed_at = db.Column(db.DateTime, nullable=True)  # 处理时间
    original_status = db.Column(db.String(20), nullable=True)  # 申请终止前的原始状态
    
    # 关系
    tenant = db.relationship('User', foreign_keys=[tenant_id], backref='contracts_as_tenant')
    landlord = db.relationship('User', foreign_keys=[landlord_id], backref='contracts_as_landlord')
    listing = db.relationship('Listing', backref='contracts')
    termination_requester = db.relationship('User', foreign_keys=[termination_requester_id])
    termination_admin = db.relationship('User', foreign_keys=[termination_admin_id])
    termination_history = db.relationship('ContractTerminationHistory', backref='contract', lazy=True, cascade='all, delete-orphan', order_by='asc(ContractTerminationHistory.created_at)')


class ContractTerminationHistory(db.Model):
    """合同终止历史记录"""
    __tablename__ = 'contract_termination_history'
    
    id = db.Column(db.Integer, primary_key=True)
    contract_id = db.Column(db.Integer, db.ForeignKey('contracts.id'), nullable=False)
    
    # 申请信息
    requester_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    request_reason = db.Column(db.Text, nullable=False)
    requested_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # 处理信息
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    admin_reason = db.Column(db.Text, nullable=True)
    processed_at = db.Column(db.DateTime, nullable=True)
    action = db.Column(db.String(20), nullable=True)  # 'approve', 'reject'
    
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # 关系
    requester = db.relationship('User', foreign_keys=[requester_id])
    admin = db.relationship('User', foreign_keys=[admin_id])

class Payment(db.Model):
    """租金支付"""
    __tablename__ = 'payments'
    id = db.Column(db.Integer, primary_key=True)
    contract_id = db.Column(db.Integer, db.ForeignKey('contracts.id'), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), default='unpaid') # unpaid, paid, overdue
    due_date = db.Column(db.Date, nullable=False)
    payment_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class News(db.Model):
    """物业公告"""
    __tablename__ = 'news'
    id = db.Column(db.Integer, primary_key=True)
    landlord_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class MaintenanceRequest(db.Model):
    """报修申请"""
    __tablename__ = 'maintenance_requests'
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    listing_id = db.Column(db.Integer, db.ForeignKey('listings.id'), nullable=False)
    category = db.Column(db.String(50), nullable=True)  # 报修类别
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="pending")  # pending, in_progress, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    tenant = db.relationship('User', foreign_keys=[tenant_id])
    listing = db.relationship('Listing', foreign_keys=[listing_id])


class MaintenanceHistory(db.Model):
    """报修处理历史记录"""
    __tablename__ = 'maintenance_history'
    id = db.Column(db.Integer, primary_key=True)
    maintenance_id = db.Column(db.Integer, db.ForeignKey('maintenance_requests.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(50), nullable=False)  # created, assigned, in_progress, completed, commented
    note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    maintenance = db.relationship('MaintenanceRequest', backref=db.backref('history', lazy=True, cascade='all, delete-orphan'))
    user = db.relationship('User', foreign_keys=[user_id])

class Complaint(db.Model):
    """投诉举报"""
    __tablename__ = 'complaints'
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    listing_id = db.Column(db.Integer, db.ForeignKey('listings.id'), nullable=True)  # 关联的房源
    target_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 被投诉人ID
    complaint_type = db.Column(db.String(50), nullable=True)  # 投诉类型
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="pending")  # pending, processing, resolved
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tenant = db.relationship('User', foreign_keys=[tenant_id])
    target_user = db.relationship('User', foreign_keys=[target_id])
    listing = db.relationship('Listing', foreign_keys=[listing_id])


class ComplaintHistory(db.Model):
    """投诉处理历史记录"""
    __tablename__ = 'complaint_history'
    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey('complaints.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(50), nullable=False)  # created, in_progress, resolved, commented
    note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    complaint = db.relationship('Complaint', backref=db.backref('history', lazy=True, cascade='all, delete-orphan'))
    user = db.relationship('User', foreign_keys=[user_id])

class Favorite(db.Model):
    """收藏房源"""
    __tablename__ = 'favorites'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    listing_id = db.Column(db.Integer, db.ForeignKey('listings.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Review(db.Model):
    """房源评价"""
    __tablename__ = 'reviews'
    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    listing_id = db.Column(db.Integer, db.ForeignKey('listings.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 星
    comment = db.Column(db.Text, nullable=True)
    parent_review_id = db.Column(db.Integer, db.ForeignKey('reviews.id'), nullable=True)  # 父评论ID，用于支持评论回复
    is_landlord_reply = db.Column(db.Boolean, default=False)  # 是否为房东回复
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 自关联，用于评论回复
    replies = db.relationship('Review', remote_side=[id], backref='parent_review', lazy=True, cascade="all, delete-orphan", single_parent=True)

class Notification(db.Model):
    """用户通知"""
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)  # 接收者
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 发送者（可选）
    
    # 通知类型：appointment_request, appointment_confirmed, appointment_cancelled
    #         contract_created, payment_due, review_posted, comment_reply, system_notice
    notification_type = db.Column(db.String(50), nullable=False)
    
    # 关联对象 ID
    related_id = db.Column(db.Integer, nullable=True)  # 相关对象ID（appointment、contract等）
    related_type = db.Column(db.String(50), nullable=True)  # 相关对象类型
    
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关联用户
    recipient = db.relationship('User', foreign_keys=[recipient_id], backref='notifications_received')
    sender = db.relationship('User', foreign_keys=[sender_id])


class Wallet(db.Model):
    """用户平台钱包"""
    __tablename__ = 'wallets'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    balance = db.Column(db.Numeric(12, 2), nullable=False, default=0)  # 账户余额
    total_recharge = db.Column(db.Numeric(12, 2), nullable=False, default=0)  # 累计充值
    total_withdraw = db.Column(db.Numeric(12, 2), nullable=False, default=0)  # 累计提现
    total_spent = db.Column(db.Numeric(12, 2), nullable=False, default=0)  # 累计消费（支付租金、服务费等）
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = db.relationship('User', backref=db.backref('wallet', uselist=False), foreign_keys=[user_id])
    transactions = db.relationship('WalletTransaction', backref='wallet', lazy=True, cascade='all, delete-orphan')


class WalletTransaction(db.Model):
    """钱包交易记录"""
    __tablename__ = 'wallet_transactions'
    id = db.Column(db.Integer, primary_key=True)
    wallet_id = db.Column(db.Integer, db.ForeignKey('wallets.id'), nullable=False)
    
    # 交易类型：recharge(充值), withdraw(提现), payment(支付租金), refund(退款), transfer(转账)
    transaction_type = db.Column(db.String(20), nullable=False)
    
    amount = db.Column(db.Numeric(12, 2), nullable=False)  # 交易金额（正数）
    balance_before = db.Column(db.Numeric(12, 2), nullable=False)  # 交易前余额
    balance_after = db.Column(db.Numeric(12, 2), nullable=False)  # 交易后余额
    
    # 关联的业务ID（支付ID、合同ID等）
    related_id = db.Column(db.Integer, nullable=True)
    related_type = db.Column(db.String(50), nullable=True)  # payment, contract, order等
    
    # 交易状态：pending(待处理), completed(已完成), failed(失败), cancelled(已取消)
    status = db.Column(db.String(20), default='completed')
    
    description = db.Column(db.String(255), nullable=True)  # 交易描述
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
