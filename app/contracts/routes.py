from . import contracts
from flask import request, jsonify
from app.models import Contract, Payment, Listing, Appointment
from app.models import User
from app.models.leasing import Notification
from app.extensions import db
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from decimal import Decimal


def create_notification(recipient_id, sender_id, notification_type, title, message, related_id=None, related_type=None):
    """创建通知"""
    notification = Notification(
        recipient_id=recipient_id,
        sender_id=sender_id,
        notification_type=notification_type,
        title=title,
        message=message,
        related_id=related_id,
        related_type=related_type,
        is_read=False
    )
    db.session.add(notification)
    return notification


@contracts.route('/preview', methods=['POST'])
@login_required
def preview_contract():
    """预览合同（不创建）"""
    data = request.get_json() or {}
    
    listing_id = data.get('listing_id')
    tenant_id = data.get('tenant_id')
    start_date = data.get('start_date')
    end_date = data.get('end_date')
    
    if not all([listing_id, tenant_id, start_date, end_date]):
        return jsonify({'error': '缺少必填参数'}), 400

    try:
        listing_id = int(listing_id)
        tenant_id = int(tenant_id)
    except (TypeError, ValueError):
        return jsonify({'error': '房源ID和租客ID必须为数字'}), 400
    
    listing = Listing.query.get_or_404(listing_id)
    if current_user.id != listing.landlord_id:
        return jsonify({'error': '只有房东才能创建合同'}), 403

    tenant = User.query.get(tenant_id)
    if not tenant or tenant.role != 'tenant':
        return jsonify({'error': '租客不存在或角色不正确'}), 404
    
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except:
        return jsonify({'error': '日期格式错误，应为 YYYY-MM-DD'}), 400
    
    if start >= end:
        return jsonify({'error': '开始日期应小于结束日期'}), 400
    
    # 检查是否已存在有效合同
    existing = Contract.query.filter_by(
        listing_id=listing_id,
        status='active'
    ).first()
    
    if existing:
        return jsonify({'error': '该房源已有有效合同'}), 409
    
    landlord = listing.landlord
    
    # 预览阶段不展示完整身份信息
    def mask_personal_info(user, role):
        """隐藏个人敏感信息"""
        return {
            'public_id': user.public_id,
            'real_name': f'{user.real_name[0]}**' if user.real_name else '***',
            'gender': role,  # 只显示身份角色（房东/租客）
            'id_card': '**************',
            'phone': f'{user.phone[:3]}****{user.phone[-4:]}' if user.phone else '***********'
        }
    
    return jsonify({
        'preview': {
            'landlord': mask_personal_info(landlord, '房东'),
            'tenant': mask_personal_info(tenant, '租客'),
            'listing': {
                'public_id': listing.public_id,
                'title': listing.title,
                'address': listing.address,
                'house_type': listing.house_type
            },
            'start_date': start_date,
            'end_date': end_date,
            'rent_amount': float(listing.price),
            'deposit_amount': float(listing.deposit) if listing.deposit else 0
        }
    }), 200


@contracts.route('', methods=['POST'])
@login_required
def create_contract():
    """房东创建租赁合同并发送通知给租客"""
    data = request.get_json() or {}
    
    listing_id = data.get('listing_id')
    tenant_id = data.get('tenant_id')
    start_date = data.get('start_date')
    end_date = data.get('end_date')
    
    if not all([listing_id, tenant_id, start_date, end_date]):
        return jsonify({'error': '缺少必填参数'}), 400

    try:
        listing_id = int(listing_id)
        tenant_id = int(tenant_id)
    except (TypeError, ValueError):
        return jsonify({'error': '房源ID和租客ID必须为数字'}), 400
    
    listing = Listing.query.get_or_404(listing_id)
    if current_user.id != listing.landlord_id:
        return jsonify({'error': '只有房东才能创建合同'}), 403

    tenant = User.query.get(tenant_id)
    if not tenant or tenant.role != 'tenant':
        return jsonify({'error': '租客不存在或角色不正确'}), 404
    
    try:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    except:
        return jsonify({'error': '日期格式错误，应为 YYYY-MM-DD'}), 400
    
    if start >= end:
        return jsonify({'error': '开始日期应小于结束日期'}), 400
    
    existing = Contract.query.filter_by(listing_id=listing_id, status='active').first()
    if existing:
        return jsonify({'error': '该房源已有有效合同'}), 409
    
    landlord = listing.landlord
    deposit_amount = Decimal(listing.price) if listing.deposit else Decimal(0)
    
    # 创建合同，状态为等待租客确认
    contract = Contract(
        tenant_id=tenant.id,
        landlord_id=listing.landlord_id,
        listing_id=listing_id,
        start_date=start,
        end_date=end,
        rent_amount=listing.price,
        deposit_amount=deposit_amount,
        landlord_signature=landlord.real_name or landlord.username,
        status='pending_tenant'
    )
    
    db.session.add(contract)
    db.session.flush()
    
    # 发送通知给租客
    create_notification(
        recipient_id=tenant.id,
        sender_id=landlord.id,
        notification_type='contract_created',
        title='新的租赁合同待确认',
        message=f'{landlord.real_name or landlord.username} 邀请您签署房源「{listing.title}」的租赁合同，请前往确认！',
        related_id=contract.id,
        related_type='contract'
    )
    
    # 先生成支付计划但不提交
    current_date = start
    payments = []
    while current_date < end:
        next_date = current_date + timedelta(days=30)
        due_date = min(next_date, end)
        payment = Payment(contract_id=contract.id, amount=contract.rent_amount, due_date=due_date, status='unpaid')
        payments.append(payment)
        current_date = next_date
    
    db.session.add_all(payments)
    db.session.commit()
    
    return jsonify({
        'message': '合同创建成功，已通知租客确认',
        'contract': {
            'id': contract.id,
            'public_id': contract.public_id,
            'listing_id': contract.listing_id,
            'listing_public_id': listing.public_id,
            'tenant_id': contract.tenant_id,
            'tenant_public_id': tenant.public_id,
            'landlord_id': contract.landlord_id,
            'landlord_public_id': landlord.public_id,
            'start_date': contract.start_date.isoformat(),
            'end_date': contract.end_date.isoformat(),
            'rent_amount': float(contract.rent_amount),
            'deposit_amount': float(contract.deposit_amount),
            'status': contract.status
        }
    }), 201


@contracts.route('', methods=['GET'])
@login_required
def list_contracts():
    """获取合同列表"""
    if current_user.role == 'landlord':
        contracts_list = Contract.query.filter_by(landlord_id=current_user.id).all()
    elif current_user.role == 'tenant':
        contracts_list = Contract.query.filter_by(tenant_id=current_user.id).all()
    elif current_user.role == 'admin':
        contracts_list = Contract.query.all()
    else:
        return jsonify({'error': '无权限查看'}), 403
    
    result = []
    for contract in contracts_list:
        result.append({
            'id': contract.id,
            'public_id': contract.public_id,
            'listing_id': contract.listing_id,
            'listing_public_id': contract.listing.public_id if contract.listing else None,
            'tenant_id': contract.tenant_id,
            'tenant_public_id': contract.tenant.public_id if contract.tenant else None,
            'tenant_name': contract.tenant.real_name or contract.tenant.username if contract.tenant else None,
            'landlord_id': contract.landlord_id,
            'landlord_public_id': contract.landlord.public_id if contract.landlord else None,
            'landlord_name': contract.landlord.real_name or contract.landlord.username if contract.landlord else None,
            'start_date': contract.start_date.isoformat(),
            'end_date': contract.end_date.isoformat(),
            'rent_amount': float(contract.rent_amount),
            'deposit_amount': float(contract.deposit_amount),
            'status': contract.status,
            'landlord_signature': contract.landlord_signature,
            'tenant_signature': contract.tenant_signature,
            'created_at': contract.created_at.strftime('%Y-%m-%d %H:%M:%S') if contract.created_at else None,
            # 终止申请相关信息
            'termination_requester_id': contract.termination_requester_id,
            'termination_reason': contract.termination_reason,
            'termination_admin_reason': contract.termination_admin_reason,
            'termination_request_at': contract.termination_request_at.strftime('%Y-%m-%d %H:%M:%S') if contract.termination_request_at else None,
            'termination_processed_at': contract.termination_processed_at.strftime('%Y-%m-%d %H:%M:%S') if contract.termination_processed_at else None
        })
    
    return jsonify({
        'total': len(result),
        'contracts': result
    }), 200


@contracts.route('/<int:contract_id>', methods=['GET'])
@login_required
def get_contract(contract_id):
    """获取合同详情（根据签署状态展示信息）"""
    contract = Contract.query.get_or_404(contract_id)
    
    if current_user.id not in [contract.tenant_id, contract.landlord_id] and current_user.role != 'admin':
        return jsonify({'error': '无权限查看'}), 403
    
    landlord = contract.landlord
    tenant = contract.tenant
    listing = contract.listing
    
    # 检查是否双方都已签署
    is_fully_signed = contract.landlord_signature and contract.tenant_signature
    
    def get_user_info(user, show_full_info):
        """根据是否完全签署返回用户信息"""
        if show_full_info:
            # 完全签署后展示完整信息
            return {
                'public_id': user.public_id,
                'real_name': user.real_name,
                'gender': user.gender,
                'id_card': user.id_card,
                'phone': user.phone
            }
        else:
            # 未完全签署时隐藏敏感信息
            return {
                'public_id': user.public_id,
                'real_name': f'{user.real_name[0]}**' if user.real_name else '***',
                'gender': user.gender,  # 可以显示性别
                'id_card': '**************',
                'phone': f'{user.phone[:3]}****{user.phone[-4:]}' if user.phone else '***********'
            }
    
    # 获取终止历史记录
    from app.models import ContractTerminationHistory
    termination_history = []
    for history in contract.termination_history:
        history_item = {
            'id': history.id,
            'requester_id': history.requester_id,
            'requester_name': (history.requester.real_name or history.requester.username) if history.requester else None,
            'request_reason': history.request_reason,
            'requested_at': history.requested_at.strftime('%Y-%m-%d %H:%M:%S') if history.requested_at else None,
            'admin_id': history.admin_id,
            'admin_name': (history.admin.real_name or history.admin.username) if history.admin else None,
            'admin_reason': history.admin_reason,
            'processed_at': history.processed_at.strftime('%Y-%m-%d %H:%M:%S') if history.processed_at else None,
            'action': history.action
        }
        termination_history.append(history_item)
    
    return jsonify({
        'id': contract.id,
        'public_id': contract.public_id,
        'landlord': get_user_info(landlord, is_fully_signed),
        'tenant': get_user_info(tenant, is_fully_signed),
        'listing': {
            'public_id': listing.public_id,
            'title': listing.title,
            'address': listing.address,
            'house_type': listing.house_type
        },
        'start_date': contract.start_date.isoformat(),
        'end_date': contract.end_date.isoformat(),
        'rent_amount': float(contract.rent_amount),
        'deposit_amount': float(contract.deposit_amount),
        'status': contract.status,
        'landlord_signature': contract.landlord_signature,
        'tenant_signature': contract.tenant_signature,
        'is_fully_signed': is_fully_signed,
        'signed_at': contract.signed_at.strftime('%Y-%m-%d %H:%M:%S') if contract.signed_at else None,
        'created_at': contract.created_at.strftime('%Y-%m-%d %H:%M:%S') if contract.created_at else None,
        # 终止申请相关信息
        'termination_requester_id': contract.termination_requester_id,
        'termination_reason': contract.termination_reason,
        'termination_admin_reason': contract.termination_admin_reason,
        'termination_request_at': contract.termination_request_at.strftime('%Y-%m-%d %H:%M:%S') if contract.termination_request_at else None,
        'termination_processed_at': contract.termination_processed_at.strftime('%Y-%m-%d %H:%M:%S') if contract.termination_processed_at else None,
        'termination_requester_name': (contract.termination_requester.real_name or contract.termination_requester.username) if contract.termination_requester else None,
        'termination_history': termination_history
    }), 200


@contracts.route('/<int:contract_id>/sign', methods=['POST'])
@login_required
def sign_contract(contract_id):
    """签署合同（支持流程控制）"""
    contract = Contract.query.get_or_404(contract_id)
    
    if current_user.id not in [contract.tenant_id, contract.landlord_id]:
        return jsonify({'error': '无权限操作'}), 403
    
    # 房东签署
    if current_user.id == contract.landlord_id:
        if contract.landlord_signature:
            return jsonify({'error': '您已签署该合同'}), 400
        contract.landlord_signature = current_user.real_name or current_user.username
    
    # 租客签署
    if current_user.id == contract.tenant_id:
        if contract.status != 'pending_tenant':
            return jsonify({'error': '当前状态无法签署'}), 400
        if contract.tenant_signature:
            return jsonify({'error': '您已签署该合同'}), 400
        contract.tenant_signature = current_user.real_name or current_user.username
        contract.status = 'active'
        contract.signed_at = datetime.utcnow()
        
        # 更新房源状态
        listing = contract.listing
        if listing:
            listing.status = 'unavailable'
        
        # 通知房东
        create_notification(
            recipient_id=contract.landlord_id,
            sender_id=current_user.id,
            notification_type='contract_signed',
            title='合同已签署完成',
            message=f'{current_user.real_name or current_user.username} 已确认并签署租赁合同「{contract.public_id}」，合同已生效！',
            related_id=contract.id,
            related_type='contract'
        )
    
    # 双方都已签署的情况（如果是房东最后签署）
    if contract.landlord_signature and contract.tenant_signature and contract.status != 'active':
        contract.status = 'active'
        contract.signed_at = datetime.utcnow()
        
        listing = contract.listing
        if listing:
            listing.status = 'unavailable'
    
    db.session.commit()
    
    return jsonify({
        'message': '签署成功',
        'contract': {
            'id': contract.id,
            'landlord_signature': contract.landlord_signature,
            'tenant_signature': contract.tenant_signature,
            'status': contract.status,
            'signed_at': contract.signed_at.strftime('%Y-%m-%d %H:%M:%S') if contract.signed_at else None
        }
    }), 200


@contracts.route('/<int:contract_id>/reject', methods=['POST'])
@login_required
def reject_contract(contract_id):
    """租客拒绝合同"""
    contract = Contract.query.get_or_404(contract_id)
    
    if current_user.id != contract.tenant_id:
        return jsonify({'error': '只有租客才能拒绝合同'}), 403
    
    if contract.status != 'pending_tenant':
        return jsonify({'error': '当前状态无法拒绝'}), 400
    
    contract.status = 'terminated'
    
    # 通知房东
    create_notification(
        recipient_id=contract.landlord_id,
        sender_id=current_user.id,
        notification_type='contract_rejected',
        title='合同被拒绝',
        message=f'{current_user.real_name or current_user.username} 已拒绝租赁合同「{contract.public_id}」',
        related_id=contract.id,
        related_type='contract'
    )
    
    db.session.commit()
    
    return jsonify({
        'message': '合同已拒绝',
        'contract': {
            'id': contract.id,
            'status': contract.status
        }
    }), 200


@contracts.route('/<int:contract_id>/request-termination', methods=['POST'])
@login_required
def request_termination(contract_id):
    """提交合同终止申请"""
    contract = Contract.query.get_or_404(contract_id)
    
    if current_user.id not in [contract.tenant_id, contract.landlord_id]:
        return jsonify({'error': '无权限操作'}), 403
    
    if contract.status != 'active':
        return jsonify({'error': '只有生效中的合同才能申请终止'}), 400
    
    data = request.get_json() or {}
    reason = data.get('reason')
    if not reason or not reason.strip():
        return jsonify({'error': '请填写终止理由'}), 400
    
    # 保存原始状态并更新为终止待审批
    contract.original_status = contract.status
    contract.status = 'termination_pending'
    contract.termination_requester_id = current_user.id
    contract.termination_reason = reason.strip()
    contract.termination_request_at = datetime.utcnow()
    
    # 创建历史记录
    from app.models import ContractTerminationHistory
    history = ContractTerminationHistory(
        contract_id=contract.id,
        requester_id=current_user.id,
        request_reason=reason.strip(),
        requested_at=contract.termination_request_at
    )
    db.session.add(history)
    
    # 通知管理员
    admins = User.query.filter_by(role='admin').all()
    for admin in admins:
        create_notification(
            recipient_id=admin.id,
            sender_id=current_user.id,
            notification_type='termination_request',
            title='收到合同终止申请',
            message=f'{current_user.real_name or current_user.username} 提交了合同「{contract.public_id}」的终止申请，请及时处理！',
            related_id=contract.id,
            related_type='contract'
        )
    
    db.session.commit()
    
    return jsonify({
        'message': '终止申请已提交，等待管理员审批',
        'contract': {
            'id': contract.id,
            'status': contract.status
        }
    }), 200


@contracts.route('/<int:contract_id>/admin-process-termination', methods=['POST'])
@login_required
def admin_process_termination(contract_id):
    """管理员处理终止申请"""
    if current_user.role != 'admin':
        return jsonify({'error': '只有管理员才能处理终止申请'}), 403
    
    contract = Contract.query.get_or_404(contract_id)
    
    if contract.status != 'termination_pending':
        return jsonify({'error': '该合同没有待处理的终止申请'}), 400
    
    data = request.get_json() or {}
    approve = data.get('approve', False)
    reason = data.get('reason')
    
    if not reason or not reason.strip():
        return jsonify({'error': '请填写处理理由'}), 400
    
    # 更新处理信息
    contract.termination_admin_id = current_user.id
    contract.termination_admin_reason = reason.strip()
    contract.termination_processed_at = datetime.utcnow()
    
    # 更新历史记录
    from app.models import ContractTerminationHistory
    # 找到最新的未处理历史记录
    history = ContractTerminationHistory.query.filter_by(
        contract_id=contract.id,
        admin_id=None
    ).order_by(ContractTerminationHistory.created_at.desc()).first()
    
    if history:
        history.admin_id = current_user.id
        history.admin_reason = reason.strip()
        history.processed_at = contract.termination_processed_at
        history.action = 'approve' if approve else 'reject'
    
    requester_name = (contract.termination_requester.real_name or contract.termination_requester.username) if contract.termination_requester else '用户'
    
    if approve:
        # 管理员同意终止
        contract.status = 'terminated'
        
        # 恢复房源状态
        listing = contract.listing
        if listing:
            listing.status = 'available'
        
        # 通知双方
        create_notification(
            recipient_id=contract.tenant_id,
            sender_id=current_user.id,
            notification_type='termination_approved',
            title='合同终止申请已批准',
            message=f'管理员已批准合同「{contract.public_id}」的终止申请，理由：{reason}',
            related_id=contract.id,
            related_type='contract'
        )
        
        create_notification(
            recipient_id=contract.landlord_id,
            sender_id=current_user.id,
            notification_type='termination_approved',
            title='合同终止申请已批准',
            message=f'管理员已批准合同「{contract.public_id}」的终止申请，理由：{reason}',
            related_id=contract.id,
            related_type='contract'
        )
        
    else:
        # 管理员拒绝终止，恢复原状态
        contract.status = contract.original_status
        contract.original_status = None
        
        # 只通知申请者
        if contract.termination_requester_id:
            create_notification(
                recipient_id=contract.termination_requester_id,
                sender_id=current_user.id,
                notification_type='termination_rejected',
                title='合同终止申请未批准',
                message=f'管理员未批准合同「{contract.public_id}」的终止申请，理由：{reason}',
                related_id=contract.id,
                related_type='contract'
            )
    
    db.session.commit()
    
    return jsonify({
        'message': '处理成功',
        'contract': {
            'id': contract.id,
            'status': contract.status
        }
    }), 200


@contracts.route('/<int:contract_id>/terminate', methods=['PUT'])
@login_required
def terminate_contract(contract_id):
    """直接终止合同（已废弃，改为审批流程）"""
    return jsonify({'error': '请使用终止申请功能，等待管理员审批'}), 400
