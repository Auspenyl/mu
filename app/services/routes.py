from . import services
from flask import request, jsonify, render_template, session, redirect, url_for
from flask_login import login_required, current_user
from app.models.leasing import MaintenanceRequest, Complaint, Listing, Contract, MaintenanceHistory, ComplaintHistory
from app.extensions import db
from datetime import datetime
from sqlalchemy import func


def _get_selected_listing(selected_listing_id, role, user_id):
    """根据角色和已选房源返回当前展示房源。"""
    if selected_listing_id:
        return Listing.query.get(selected_listing_id)
    if role == 'tenant':
        contract = Contract.query.filter_by(tenant_id=user_id, status='active').first()
        if contract:
            return Listing.query.get(contract.listing_id)
        return None
    if role == 'landlord':
        return Listing.query.filter_by(landlord_id=user_id).first()
    return None


def _load_service_records(role, user_id, listing):
    """按角色加载报修和投诉记录。"""
    if role == 'tenant':
        maintenance_requests = MaintenanceRequest.query.filter_by(tenant_id=user_id).order_by(MaintenanceRequest.created_at.desc()).all()
        complaints = Complaint.query.filter_by(tenant_id=user_id).order_by(Complaint.created_at.desc()).all()
        return maintenance_requests, complaints

    if role == 'landlord':
        maintenance_requests = []
        complaints = []
        if listing:
            maintenance_requests = MaintenanceRequest.query.filter_by(listing_id=listing.id).order_by(MaintenanceRequest.created_at.desc()).all()
            complaints = Complaint.query.filter_by(listing_id=listing.id).order_by(Complaint.created_at.desc()).all()
        return maintenance_requests, complaints

    if listing:
        maintenance_requests = MaintenanceRequest.query.filter_by(listing_id=listing.id).order_by(MaintenanceRequest.created_at.desc()).all()
        complaints = Complaint.query.filter_by(listing_id=listing.id).order_by(Complaint.created_at.desc()).all()
        return maintenance_requests, complaints

    maintenance_requests = MaintenanceRequest.query.order_by(MaintenanceRequest.created_at.desc()).all()
    complaints = Complaint.query.order_by(Complaint.created_at.desc()).all()
    return maintenance_requests, complaints


# ========== 页面路由 - 服务中心 ==========
@services.route('/page')
@login_required
def services_page():
    """服务中心页面"""
    selected_listing_id = session.get('selected_listing_id')
    if current_user.role in ('tenant', 'landlord') and not selected_listing_id:
        return redirect(url_for('services.select_listing'))

    listing = _get_selected_listing(selected_listing_id, current_user.role, current_user.id)
    maintenance_requests, complaints = _load_service_records(current_user.role, current_user.id, listing)
    
    return render_template('services.html',
                         listing=listing,
                         maintenance_requests=maintenance_requests,
                         complaints=complaints)


@services.route('/page/clear-selection', methods=['POST'])
@login_required
def clear_selection():
    """清除选择的房源"""
    session.pop('selected_listing_id', None)
    return jsonify({'success': True})



@services.route('/select', methods=['GET', 'POST'])
@login_required
def select_listing():
    """房源选择页面：租客/房东/管理员可选择要进入服务中心的房源"""
    if request.method == 'POST':
        data = request.get_json() or {}
        listing_id = data.get('listing_id')
        if not listing_id:
            # 管理员可以选择不选房源，查看全部
            if current_user.role == 'admin':
                session.pop('selected_listing_id', None)
                return jsonify({'success': True, 'redirect': url_for('services.services_page')})
            return jsonify({'error': '请选择一个房源'}), 400
        listing = Listing.query.get(listing_id)
        if not listing:
            return jsonify({'error': '房源不存在'}), 404
        session['selected_listing_id'] = listing.id
        return jsonify({'success': True, 'redirect': url_for('services.services_page')})

    # GET: 列出可选房源
    listings = []
    if current_user.role == 'tenant':
        # 列出租客的活跃合同对应房源
        contracts = Contract.query.filter_by(tenant_id=current_user.id).filter(Contract.status.in_(['active','pending'])).all()
        listing_ids = [c.listing_id for c in contracts]
        listings = Listing.query.filter(Listing.id.in_(listing_ids)).all() if listing_ids else []
    elif current_user.role == 'landlord':
        listings = Listing.query.filter_by(landlord_id=current_user.id).all()
    else:
        # 管理员：列出所有房源
        listings = Listing.query.order_by(Listing.id.desc()).all()

    return render_template('services_select.html', listings=listings)


# ========== Maintenance / Complaint actions ==========
@services.route('/maintenance/<int:req_id>/cancel', methods=['POST'])
@login_required
def cancel_maintenance(req_id):
    req = MaintenanceRequest.query.get(req_id)
    if not req:
        return jsonify({'error': '报修不存在'}), 404
    # 只有提交者或管理员可以撤销
    if not (current_user.role == 'admin' or req.tenant_id == current_user.id):
        return jsonify({'error': '没有权限'}), 403
    if req.status in ('cancelled','completed','resolved'):
        return jsonify({'error': '无法撤销'}), 400
    data = request.get_json() or {}
    note = data.get('note') or '用户撤销'
    req.status = 'cancelled'
    db.session.add(req)
    # 记录历史
    h = MaintenanceHistory(maintenance_id=req.id, user_id=current_user.id, action='cancelled', note=note)
    db.session.add(h)
    db.session.commit()
    return jsonify({'success': True})


@services.route('/complaints/<int:comp_id>/cancel', methods=['POST'])
@login_required
def cancel_complaint(comp_id):
    comp = Complaint.query.get(comp_id)
    if not comp:
        return jsonify({'error': '投诉不存在'}), 404
    if not (current_user.role == 'admin' or comp.tenant_id == current_user.id):
        return jsonify({'error': '没有权限'}), 403
    if comp.status in ('resolved','cancelled'):
        return jsonify({'error': '无法撤销'}), 400
    data = request.get_json() or {}
    note = data.get('note') or '用户撤销'
    comp.status = 'cancelled'
    db.session.add(comp)
    ch = ComplaintHistory(complaint_id=comp.id, user_id=current_user.id, action='cancelled', note=note)
    db.session.add(ch)
    db.session.commit()
    return jsonify({'success': True})


@services.route('/maintenance/<int:req_id>/reply', methods=['POST'])
@login_required
def reply_maintenance(req_id):
    """房东或管理员对报修进行回复/处理/标记状态"""
    req = MaintenanceRequest.query.get(req_id)
    if not req:
        return jsonify({'error': '报修不存在'}), 404
    data = request.get_json() or {}
    action = data.get('action')  # in_progress, completed, commented
    note = (data.get('note') or '').strip()
    # 权限：房东需为该房源房东，管理员可操作
    if current_user.role == 'landlord':
        if not req.listing or req.listing.landlord_id != current_user.id:
            return jsonify({'error': '没有权限'}), 403
    elif current_user.role != 'admin':
        return jsonify({'error': '只有房东或管理员可以操作'}), 403

    if not note:
        return jsonify({'error': '请输入处理内容'}), 400

    if action in ('in_progress','completed'):
        req.status = action if action == 'in_progress' else 'completed'
    # 记录历史
    mh_action = action if action else 'commented'
    mh = MaintenanceHistory(maintenance_id=req.id, user_id=current_user.id, action=mh_action, note=note)
    db.session.add(mh)
    db.session.add(req)
    db.session.commit()
    return jsonify({'success': True})


@services.route('/complaints/<int:comp_id>/update', methods=['POST'])
@login_required
def admin_update_complaint(comp_id):
    """管理员修改投诉状态或添加处理记录"""
    if current_user.role != 'admin':
        return jsonify({'error': '只有管理员可以操作'}), 403
    comp = Complaint.query.get(comp_id)
    if not comp:
        return jsonify({'error': '投诉不存在'}), 404
    data = request.get_json() or {}
    status = data.get('status')
    note = data.get('note')
    # 投诉只有管理员可以变更最终状态
    if status:
        # 若投诉已为终态(resolved/cancelled)，仍允许管理员修改，但应记录历史
        comp.status = status
    db.session.add(comp)
    ch = ComplaintHistory(complaint=comp, user_id=current_user.id, action=(status or 'commented'), note=note)
    db.session.add(ch)
    db.session.commit()
    return jsonify({'success': True})


# ========== API - 创建报修 ==========
@services.route('/maintenance', methods=['POST'])
@login_required
def create_maintenance():
    """创建报修"""
    data = request.get_json() or {}
    
    listing_id = data.get('listing_id') or session.get('selected_listing_id')
    category = data.get('category')
    description = data.get('description')
    
    if not description or not listing_id:
        return jsonify({'error': '缺少必填参数'}), 400
    
    # 验证房源
    listing = Listing.query.get(listing_id)
    if not listing:
        return jsonify({'error': '房源不存在'}), 404
    
    # 创建报修
    req = MaintenanceRequest(
        tenant_id=current_user.id,
        listing_id=listing_id,
        category=category,
        description=description,
        status='pending'
    )
    db.session.add(req)
    db.session.commit()
    
    # 记录创建历史
    mh = MaintenanceHistory(maintenance_id=req.id, user_id=current_user.id, action='created', note=description)
    db.session.add(mh)
    db.session.commit()
    
    return jsonify({'message': '报修提交成功'}), 201


# ========== API - 创建投诉 ==========
@services.route('/complaints', methods=['POST'])
@login_required
def create_complaint():
    """创建投诉"""
    data = request.get_json() or {}
    
    listing_id = data.get('listing_id') or session.get('selected_listing_id')
    complaint_type = data.get('complaint_type')
    target_id = data.get('target_id')
    description = data.get('description')
    
    if not description:
        return jsonify({'error': '缺少必填参数'}), 400
    
    # 创建投诉
    comp = Complaint(
        tenant_id=current_user.id,
        listing_id=listing_id,
        target_id=target_id,
        complaint_type=complaint_type,
        description=description,
        status='pending'
    )
    db.session.add(comp)
    ch = ComplaintHistory(complaint=comp, user_id=current_user.id, action='created', note=comp.description)
    db.session.add(ch)
    db.session.commit()

    return jsonify({'message': '投诉提交成功'}), 201


# ========== 管理员专用 API ==========

@services.route('/complaints/<int:comp_id>/status', methods=['PUT'])
@login_required
def update_complaint_status(comp_id):
    """管理员更新投诉状态"""
    if current_user.role != 'admin':
        return jsonify({'error': '只有管理员可以操作'}), 403
    comp = Complaint.query.get(comp_id)
    if not comp:
        return jsonify({'error': '投诉不存在'}), 404
    data = request.get_json() or {}
    status = data.get('status')
    if not status:
        return jsonify({'error': '缺少状态参数'}), 400
    comp.status = status
    db.session.add(comp)
    note = data.get('note') or f'管理员更新状态为 {status}'
    ch = ComplaintHistory(complaint=comp, user_id=current_user.id, action=status, note=note)
    db.session.add(ch)
    db.session.commit()
    return jsonify({'message': '状态更新成功'})


@services.route('/maintenance/list', methods=['GET'])
@login_required
def list_maintenance_admin():
    """管理员获取所有报修请求列表"""
    if current_user.role != 'admin':
        return jsonify({'error': '无权限'}), 403
    reqs = MaintenanceRequest.query.order_by(MaintenanceRequest.created_at.desc()).all()
    result = []
    for r in reqs:
        result.append({
            'id': r.id,
            'tenant_id': r.tenant_id,
            'tenant_name': (r.tenant.real_name or r.tenant.username) if r.tenant else str(r.tenant_id),
            'listing_id': r.listing_id,
            'listing_title': r.listing.title if r.listing else f'房源#{r.listing_id}',
            'category': r.category or '未分类',
            'description': r.description,
            'status': r.status,
            'created_at': r.created_at.strftime('%Y-%m-%d %H:%M') if r.created_at else '-'
        })
    return jsonify({'total': len(result), 'requests': result})


@services.route('/maintenance/<int:req_id>/status', methods=['PUT'])
@login_required
def update_maintenance_status(req_id):
    """管理员更新报修状态"""
    if current_user.role != 'admin':
        return jsonify({'error': '只有管理员可以操作'}), 403
    req = MaintenanceRequest.query.get(req_id)
    if not req:
        return jsonify({'error': '报修不存在'}), 404
    data = request.get_json() or {}
    status = data.get('status')
    if not status:
        return jsonify({'error': '缺少状态参数'}), 400
    req.status = status
    db.session.add(req)
    note = (data.get('note') or '').strip() or f'管理员更新状态为 {status}'
    mh = MaintenanceHistory(maintenance_id=req.id, user_id=current_user.id, action=status, note=note)
    db.session.add(mh)
    db.session.commit()
    return jsonify({'message': '状态更新成功'})


@services.route('/admin/users', methods=['GET'])
@login_required
def admin_list_users():
    """管理员获取用户列表（按角色筛选）"""
    if current_user.role != 'admin':
        return jsonify({'error': '无权限'}), 403
    from app.models import User
    role = request.args.get('role')
    query = User.query
    if role:
        query = query.filter_by(role=role)
    users = query.order_by(User.id.asc()).all()
    result = [{
        'id': u.id,
        'public_id': u.public_id,
        'username': u.username,
        'real_name': u.real_name,
        'phone': u.phone,
        'email': u.email,
        'role': u.role,
        'is_active': u.is_active,
        'created_at': u.created_at.strftime('%Y-%m-%d') if u.created_at else '-'
    } for u in users]
    return jsonify({'total': len(result), 'users': result})


@services.route('/admin/listings', methods=['GET'])
@login_required
def admin_list_listings():
    """管理员获取所有房源列表"""
    if current_user.role != 'admin':
        return jsonify({'error': '无权限'}), 403
    listings = Listing.query.order_by(Listing.id.asc()).all()
    result = [{
        'id': l.id,
        'public_id': l.public_id,
        'title': l.title,
        'landlord_id': l.landlord_id,
        'landlord_name': (l.landlord.real_name or l.landlord.username) if l.landlord else str(l.landlord_id),
        'rent': float(l.rent),
        'area_name': l.area_name,
        'status': l.status,
        'created_at': l.created_at.strftime('%Y-%m-%d') if l.created_at else '-'
    } for l in listings]
    return jsonify({'total': len(result), 'listings': result})
