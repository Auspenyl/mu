from . import appointments
from flask import request, jsonify
from app.models import Appointment, Listing, User
from app.extensions import db
from flask_login import login_required, current_user
from datetime import datetime
from app.services.notification_service import notify_appointment_requested, notify_appointment_confirmed, notify_appointment_cancelled


@appointments.route('', methods=['POST'])
@login_required
def create_appointment():
    """创建预约看房"""
    data = request.get_json() or {}
    
    listing_id = data.get('listing_id')
    appointment_time = data.get('appointment_time')  # ISO格式时间
    
    if not all([listing_id, appointment_time]):
        return jsonify({'error': '缺少必填参数: listing_id, appointment_time'}), 400
    
    # 验证房源存在
    listing = Listing.query.get(listing_id)
    if not listing:
        return jsonify({'error': '房源不存在'}), 404
    
    # 只有租客才能预约
    if current_user.role not in ['tenant']:
        return jsonify({'error': '只有租客才能预约看房'}), 403
    
    # 检查是否已经预约过
    existing = Appointment.query.filter_by(
        tenant_id=current_user.id,
        listing_id=listing_id,
        status='pending'
    ).first()
    
    if existing:
        return jsonify({'error': '已经有待处理的预约'}), 409
    
    try:
        # JS toISOString() returns with 'Z', which older Python fromisoformat doesn't like
        clean_time = appointment_time.replace('Z', '+00:00')
        app_time = datetime.fromisoformat(clean_time)
        # Convert to naive local time for consistency with other dates
        app_time = app_time.replace(tzinfo=None)
    except Exception as e:
        return jsonify({'error': f'时间格式错误，应使用 ISO 格式: {str(e)}'}), 400
    
    # 创建预约
    appointment = Appointment(
        tenant_id=current_user.id,
        listing_id=listing_id,
        appointment_time=app_time,
        status='pending'
    )
    
    db.session.add(appointment)
    db.session.commit()
    
    # 通知房东有新预约请求
    notify_appointment_requested(
        appointment.id,
        listing.landlord_id,
        current_user.id,
        current_user.username
    )
    
    return jsonify({
        'message': '预约成功',
        'appointment': {
            'id': appointment.id,
            'listing_id': appointment.listing_id,
            'tenant_id': appointment.tenant_id,
            'appointment_time': appointment.appointment_time.isoformat(),
            'status': appointment.status,
            'created_at': appointment.created_at.strftime('%Y-%m-%d %H:%M:%S') if appointment.created_at else None
        }
    }), 201


@appointments.route('', methods=['GET'])
@login_required
def list_appointments():
    """获取预约列表"""
    # 房东查看自己的房源预约，租客查看自己的预约
    if current_user.role == 'landlord':
        # 房东查看自己房源的所有预约
        appointments_list = Appointment.query.join(Listing).filter(
            Listing.landlord_id == current_user.id
        ).all()
    elif current_user.role == 'tenant':
        # 租客查看自己的预约
        appointments_list = Appointment.query.filter_by(tenant_id=current_user.id).all()
    else:
        return jsonify({'error': '无权限查看'}), 403
    
    result = []
    for app in appointments_list:
        result.append({
            'id': app.id,
            'listing_id': app.listing_id,
            'tenant_id': app.tenant_id,
            'appointment_time': app.appointment_time.isoformat(),
            'status': app.status,
            'created_at': app.created_at.strftime('%Y-%m-%d %H:%M:%S') if app.created_at else None
        })
    
    return jsonify({
        'total': len(result),
        'appointments': result
    }), 200


@appointments.route('/<int:appointment_id>', methods=['GET'])
@login_required
def get_appointment(appointment_id):
    """获取预约详情"""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # 权限检查：只有租客本人或房东才能查看
    listing = Listing.query.get(appointment.listing_id)
    if current_user.id != appointment.tenant_id and current_user.id != listing.landlord_id:
        return jsonify({'error': '无权限查看'}), 403
    
    return jsonify({
        'id': appointment.id,
        'listing_id': appointment.listing_id,
        'tenant_id': appointment.tenant_id,
        'appointment_time': appointment.appointment_time.isoformat(),
        'status': appointment.status,
        'created_at': appointment.created_at.strftime('%Y-%m-%d %H:%M:%S') if appointment.created_at else None
    }), 200


@appointments.route('/<int:appointment_id>/confirm', methods=['PUT'])
@login_required
def confirm_appointment(appointment_id):
    """房东确认预约"""
    appointment = Appointment.query.get_or_404(appointment_id)
    listing = Listing.query.get(appointment.listing_id)
    
    # 只有房东才能确认
    if current_user.id != listing.landlord_id:
        return jsonify({'error': '只有房东才能确认预约'}), 403
    
    if appointment.status != 'pending':
        return jsonify({'error': f'预约状态为 {appointment.status}，无法确认'}), 400
    
    appointment.status = 'confirmed'
    db.session.commit()
    
    # 通知租客预约已确认
    notify_appointment_confirmed(appointment.id, appointment.tenant_id)
    
    return jsonify({
        'message': '预约已确认',
        'appointment': {
            'id': appointment.id,
            'status': appointment.status
        }
    }), 200


@appointments.route('/<int:appointment_id>/cancel', methods=['PUT'])
@login_required
def cancel_appointment(appointment_id):
    """取消预约"""
    appointment = Appointment.query.get_or_404(appointment_id)
    listing = Listing.query.get(appointment.listing_id)
    
    # 只有租客本人或房东才能取消
    is_tenant = current_user.id == appointment.tenant_id
    is_landlord = current_user.id == listing.landlord_id
    
    if not (is_tenant or is_landlord):
        return jsonify({'error': '无权限取消'}), 403
    
    if appointment.status == 'cancelled':
        return jsonify({'error': '预约已取消'}), 400
    
    appointment.status = 'cancelled'
    db.session.commit()
    
    # 通知另一方预约已取消
    if is_tenant:
        # 租客取消，通知房东
        notify_appointment_cancelled(appointment.id, listing.landlord_id)
    else:
        # 房东取消，通知租客
        notify_appointment_cancelled(appointment.id, appointment.tenant_id)
    
    return jsonify({
        'message': '预约已取消',
        'appointment': {
            'id': appointment.id,
            'status': appointment.status
        }
    }), 200
