from . import auth
from flask import request, jsonify
from app.models import User
from app.extensions import db, login_manager
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime


@auth.route('/register', methods=['POST'])
def register():
    """用户注册"""
    data = request.get_json() or {}
    
    # 参数验证 - 新增必填字段
    required_fields = ['username', 'password', 'role', 'real_name', 'phone', 'gender', 'id_card']
    if not all([data.get(field) for field in required_fields]):
        return jsonify({'error': '缺少必填参数: username, password, role, real_name, phone, gender, id_card'}), 400
    
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    role = data.get('role', 'tenant').strip()  # tenant, landlord, admin
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()
    real_name = data.get('real_name', '').strip()
    gender = data.get('gender', '').strip()
    id_card = data.get('id_card', '').strip()
    
    # 验证用户名长度
    if len(username) < 3 or len(username) > 80:
        return jsonify({'error': '用户名长度应在 3-80 之间'}), 400
    
    # 验证密码长度
    if len(password) < 6:
        return jsonify({'error': '密码长度不能少于 6 位'}), 400
    
    # 验证角色
    if role not in ['tenant', 'landlord', 'admin']:
        return jsonify({'error': '角色只能是 tenant/landlord/admin'}), 400
    
    # 验证性别
    if gender not in ['男', '女']:
        return jsonify({'error': '性别只能是 男 或 女'}), 400
    
    # 验证身份证格式
    if len(id_card) != 18:
        return jsonify({'error': '身份证号必须是18位'}), 400
    
    # 检查用户名是否已存在
    if User.query.filter_by(username=username).first():
        return jsonify({'error': '用户名已存在'}), 409
    
    # 检查邮箱是否已使用
    if email and User.query.filter_by(email=email).first():
        return jsonify({'error': '邮箱已被注册'}), 409
    
    # 检查手机是否已使用
    if User.query.filter_by(phone=phone).first():
        return jsonify({'error': '手机号已被注册'}), 409
    
    # 房东角色需要验证邀请码
    if role == 'landlord':
        invite_code = data.get('invite_code', '').strip()
        from app.models.config import SystemConfig
        config = SystemConfig.query.filter_by(key='landlord_invite_code').first()
        valid_code = config.value if config else 'LANDLORD123'
        if invite_code != valid_code:
            return jsonify({'error': '房东邀请码不正确'}), 400
    
    # 生成业务 ID
    from app.utils.id_generator import generate_user_id
    public_id = generate_user_id(role)
    
    # 创建新用户 - 所有必填字段都设置
    user = User(
        username=username,
        password_hash=generate_password_hash(password),
        role=role,
        phone=phone,
        email=email if email else None,
        real_name=real_name,
        gender=gender,
        id_card=id_card,
        is_active=True,
        public_id=public_id  # 添加业务 ID
    )
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify({
        'message': '注册成功',
        'user': {
            'id': user.id,
            'public_id': user.public_id,
            'username': user.username,
            'role': user.role,
            'email': user.email,
            'phone': user.phone,
            'real_name': user.real_name,
            'gender': user.gender,
            'id_card': user.id_card
        }
    }), 201


@auth.route('/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json() or {}
    
    if not all([data.get('username'), data.get('password')]):
        return jsonify({'error': '缺少必填参数: username, password'}), 400
    
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    user = User.query.filter_by(username=username).first()
    
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'error': '用户名或密码错误'}), 401
    
    if not user.is_active:
        return jsonify({'error': '该账户已被禁用'}), 403
    
    # 登录用户
    login_user(user, remember=data.get('remember_me', False))
    
    return jsonify({
        'message': '登录成功',
        'user': {
            'id': user.id,
            'public_id': user.public_id,
            'username': user.username,
            'role': user.role,
            'email': user.email,
            'phone': user.phone,
            'real_name': user.real_name
        }
    }), 200


@auth.route('/logout', methods=['POST'])
@login_required
def logout():
    """用户登出"""
    logout_user()
    return jsonify({'message': '登出成功'}), 200


@auth.route('/profile', methods=['GET'])
@login_required
def get_profile():
    """获取当前用户信息"""
    user = current_user
    return jsonify({
        'id': user.id,
        'username': user.username,
        'role': user.role,
        'email': user.email,
        'phone': user.phone,
        'real_name': user.real_name,
        'is_active': user.is_active,
        'created_at': user.created_at.strftime('%Y-%m-%d %H:%M:%S') if user.created_at else None
    }), 200


@auth.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    """更新用户信息"""
    data = request.get_json() or {}
    user = current_user
    
    # 允许更新的字段
    if 'email' in data:
        # 检查邮箱是否已被他人使用
        existing = User.query.filter_by(email=data['email']).filter(User.id != user.id).first()
        if existing:
            return jsonify({'error': '邮箱已被他人使用'}), 409
        user.email = data['email']
    
    if 'phone' in data:
        # 检查手机是否已被他人使用
        existing = User.query.filter_by(phone=data['phone']).filter(User.id != user.id).first()
        if existing:
            return jsonify({'error': '手机号已被他人使用'}), 409
        user.phone = data['phone']
    
    if 'real_name' in data:
        user.real_name = data['real_name']
    
    if 'gender' in data:
        user.gender = data['gender']
    
    if 'id_card' in data:
        user.id_card = data['id_card']
    
    db.session.commit()
    
    return jsonify({
        'message': '个人信息更新成功',
        'user': {
            'id': user.id,
            'public_id': user.public_id,
            'username': user.username,
            'role': user.role,
            'email': user.email,
            'phone': user.phone,
            'real_name': user.real_name,
            'gender': user.gender,
            'id_card': user.id_card
        }
    }), 200


@auth.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """修改密码"""
    data = request.get_json() or {}
    
    if not all([data.get('old_password'), data.get('new_password')]):
        return jsonify({'error': '缺少必填参数'}), 400
    
    user = current_user
    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')
    
    # 验证旧密码
    if not check_password_hash(user.password_hash, old_password):
        return jsonify({'error': '旧密码错误'}), 401
    
    # 验证新密码长度
    if len(new_password) < 6:
        return jsonify({'error': '新密码长度不能少于 6 位'}), 400
    
    # 更新密码
    user.password_hash = generate_password_hash(new_password)
    db.session.commit()
    
    return jsonify({'message': '密码修改成功'}), 200


@auth.route('/admin/users/<int:user_id>/toggle_status', methods=['PUT'])
@login_required
def toggle_user_status(user_id):
    """封禁/解封用户 (管理员)"""
    if current_user.role != 'admin':
        return jsonify({'error': '无权限'}), 403
    
    user = User.query.get_or_404(user_id)
    if user.role == 'admin':
        return jsonify({'error': '不能封禁管理员账号'}), 403
        
    user.is_active = not user.is_active
    db.session.commit()
    
    return jsonify({'message': f"用户已{'解封' if user.is_active else '封禁'}"}), 200

@auth.route('/admin/invite_code', methods=['PUT'])
@login_required
def update_invite_code():
    """更新房东注册邀请码 (管理员)"""
    if current_user.role != 'admin':
        return jsonify({'error': '无权限'}), 403
    
    data = request.get_json() or {}
    new_code = data.get('invite_code', '').strip()
    
    if not new_code:
        return jsonify({'error': '邀请码不能为空'}), 400
        
    from app.models.config import SystemConfig
    config = SystemConfig.query.filter_by(key='landlord_invite_code').first()
    
    if config:
        config.value = new_code
    else:
        config = SystemConfig(key='landlord_invite_code', value=new_code, description='房东注册邀请码')
        db.session.add(config)
        
    db.session.commit()
    
    return jsonify({'message': '邀请码更新成功'}), 200
