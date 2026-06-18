"""
通知相关的 API 路由
"""
from flask import request, jsonify, render_template
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Notification
from app.services.notification_service import NotificationService
from . import notifications_bp
from app.models import Listing, User
from sqlalchemy import or_, and_


@notifications_bp.route('', methods=['GET'])
@login_required
def notifications_page():
    """通知中心页面"""
    return render_template('notifications.html')


@notifications_bp.route('/list', methods=['GET'])
@login_required
def get_notifications():
    """获取当前用户的通知列表"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    unread_only = request.args.get('unread_only', 'false').lower() == 'true'
    
    query = Notification.query.filter_by(recipient_id=current_user.id)
    
    if unread_only:
        query = query.filter_by(is_read=False)
    
    query = query.order_by(Notification.created_at.desc())
    
    paginated = query.paginate(page=page, per_page=per_page)
    
    notifications = [
        {
            'id': n.id,
            'notification_type': n.notification_type,
            'title': n.title,
            'message': n.message,
            'is_read': n.is_read,
            'sender': {
                'id': n.sender.id,
                'username': n.sender.username,
                'avatar': n.sender.avatar
            } if n.sender else None,
            'related_id': n.related_id,
            'related_type': n.related_type,
            'created_at': n.created_at.isoformat()
        }
        for n in paginated.items
    ]
    
    return jsonify({
        'code': 0,
        'message': '成功',
        'data': {
            'notifications': notifications,
            'total': paginated.total,
            'page': page,
            'per_page': per_page,
            'pages': paginated.pages
        }
    })


@notifications_bp.route('/unread-count', methods=['GET'])
@login_required
def get_unread_count():
    """获取未读通知数"""
    count = NotificationService.get_unread_count(current_user.id)
    return jsonify({
        'code': 0,
        'message': '成功',
        'data': {
            'unread_count': count
        }
    })


@notifications_bp.route('/<int:notification_id>/read', methods=['POST'])
@login_required
def mark_as_read(notification_id):
    """标记通知为已读"""
    notification = Notification.query.get(notification_id)
    
    if not notification:
        return jsonify({'code': 404, 'message': '通知不存在'}), 404
    
    if notification.recipient_id != current_user.id:
        return jsonify({'code': 403, 'message': '没有权限'}), 403
    
    notification.is_read = True
    db.session.commit()
    
    return jsonify({
        'code': 0,
        'message': '已标记为已读'
    })


@notifications_bp.route('/read-all', methods=['POST'])
@login_required
def mark_all_as_read():
    """标记所有通知为已读"""
    NotificationService.mark_all_as_read(current_user.id)
    return jsonify({
        'code': 0,
        'message': '所有通知已标记为已读'
    })


@notifications_bp.route('/<int:notification_id>', methods=['DELETE'])
@login_required
def delete_notification(notification_id):
    """删除通知"""
    notification = Notification.query.get(notification_id)
    
    if not notification:
        return jsonify({'code': 404, 'message': '通知不存在'}), 404
    
    if notification.recipient_id != current_user.id:
        return jsonify({'code': 403, 'message': '没有权限'}), 403
    
    db.session.delete(notification)
    db.session.commit()
    
    return jsonify({
        'code': 0,
        'message': '通知已删除'
    })


@notifications_bp.route('/delete-all', methods=['DELETE'])
@login_required
def delete_all_notifications():
    """删除所有通知"""
    Notification.query.filter_by(recipient_id=current_user.id).delete()
    db.session.commit()
    
    return jsonify({
        'code': 0,
        'message': '所有通知已删除'
    })


@notifications_bp.route('/conversations', methods=['GET'])
@login_required
def get_conversations():
    """按房源与对方用户聚合会话列表"""
    from app.models import Conversation, Message, Listing, User
    from sqlalchemy import or_

    # 查找当前用户作为房东或租客的全部会话
    convs = Conversation.query.filter(
        or_(Conversation.landlord_id == current_user.id, Conversation.tenant_id == current_user.id)
    ).all()

    conversations = []
    for c in convs:
        if c.tenant_id == c.landlord_id:
            continue
        # 对方信息
        other_user_id = c.tenant_id if current_user.id == c.landlord_id else c.landlord_id
        other_user = User.query.get(other_user_id)
        other_username = other_user.username if other_user else f'用户#{other_user_id}'

        listing = Listing.query.get(c.listing_id)
        listing_title = listing.title if listing else f'房源#{c.listing_id}'

        # 获取最后一条消息
        last_msg = Message.query.filter_by(conversation_id=c.id).order_by(Message.created_at.desc()).first()
        if not last_msg:
            continue

        # 获取未读数量 (发送者是对方，且未读)
        unread_count = Message.query.filter_by(
            conversation_id=c.id, sender_id=other_user_id, is_read=False
        ).count()

        conversations.append({
            'conversation_id': c.id,
            'listing_id': c.listing_id,
            'listing_title': listing_title,
            'other_user': {
                'id': other_user_id,
                'username': other_username
            },
            'last_message': last_msg.content,
            'last_at': last_msg.created_at.isoformat(),
            'unread_count': unread_count
        })

    # 排序：按最后时间降序
    conversations.sort(key=lambda x: x['last_at'], reverse=True)

    return jsonify({'code': 0, 'data': {'conversations': conversations}})


@notifications_bp.route('/conversations/<int:listing_id>/<int:other_user_id>', methods=['GET'])
@login_required
def get_conversation_messages(listing_id, other_user_id):
    """获取两个用户在某房源下的消息（按时间升序）"""
    from app.models import Conversation, Message
    from sqlalchemy import or_, and_

    if current_user.id == other_user_id:
        return jsonify({'code': 400, 'message': '不能与自己对话'})

    conv = Conversation.query.filter(
        Conversation.listing_id == listing_id,
        or_(
            and_(Conversation.landlord_id == current_user.id, Conversation.tenant_id == other_user_id),
            and_(Conversation.tenant_id == current_user.id, Conversation.landlord_id == other_user_id)
        )
    ).first()

    if not conv:
        return jsonify({'code': 0, 'data': {'messages': []}})

    msgs = Message.query.filter_by(conversation_id=conv.id).order_by(Message.created_at.asc()).all()

    result = []
    for m in msgs:
        result.append({
            'id': m.id,
            'from': m.sender_id,
            'to': other_user_id if m.sender_id == current_user.id else current_user.id,
            'message': m.content,
            'is_read': m.is_read,
            'created_at': m.created_at.isoformat()
        })

    # 标记当前用户收到的消息为已读
    Message.query.filter_by(conversation_id=conv.id, sender_id=other_user_id, is_read=False).update({'is_read': True})
    db.session.commit()

    return jsonify({'code': 0, 'data': {'messages': result, 'conversation_id': conv.id}})


@notifications_bp.route('/conversations/<int:listing_id>/<int:other_user_id>/send', methods=['POST'])
@login_required
def send_conversation_message(listing_id, other_user_id):
    """在会话中发送消息给对方"""
    from app.models import Conversation, Message, Listing
    from sqlalchemy import or_, and_
    data = request.get_json(silent=True) or request.form
    message = (data.get('message') or '').strip()
    if not message:
        return jsonify({'code': 400, 'message': '消息不能为空'}), 400

    conv = Conversation.query.filter(
        Conversation.listing_id == listing_id,
        or_(
            and_(Conversation.landlord_id == current_user.id, Conversation.tenant_id == other_user_id),
            and_(Conversation.tenant_id == current_user.id, Conversation.landlord_id == other_user_id)
        )
    ).first()

    if not conv:
        listing = Listing.query.get(listing_id)
        if not listing:
            return jsonify({'code': 404, 'message': '房源不存在'})
            
        landlord_id = listing.landlord_id
        if current_user.id == landlord_id:
            tenant_id = other_user_id
        else:
            tenant_id = current_user.id
            
        conv = Conversation(listing_id=listing_id, landlord_id=landlord_id, tenant_id=tenant_id)
        db.session.add(conv)
        db.session.commit()

    msg = Message(
        conversation_id=conv.id,
        sender_id=current_user.id,
        content=message
    )
    db.session.add(msg)
    conv.last_message_at = db.func.now()
    db.session.commit()

    # 发送通知给对方
    recipient_id = conv.landlord_id if current_user.id == conv.tenant_id else conv.tenant_id
    from app.services.notification_service import NotificationService
    from app.models import Notification
    
    # 避免重复发送通知：只有当没有未读通知时才创建新的
    existing_notif = Notification.query.filter_by(
        recipient_id=recipient_id,
        sender_id=current_user.id,
        related_id=conv.listing_id,
        is_read=False
    ).first()
    
    if not existing_notif:
        NotificationService.create_notification(
            recipient_id=recipient_id,
            sender_id=current_user.id,
            notification_type='consultation' if current_user.id == conv.tenant_id else 'consultation_reply',
            title='新消息提醒',
            message=message[:50] + '...' if len(message) > 50 else message,
            related_id=conv.listing_id,
            related_type='Listing'
        )

    # 实时推送
    try:
        from app.extensions import socketio
        if socketio is not None:
            payload = {
                'id': msg.id,
                'conversation_id': conv.id,
                'sender_id': msg.sender_id,
                'content': msg.content,
                'is_read': msg.is_read,
                'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S') if msg.created_at else ''
            }
            socketio.emit('new_message', payload, room=f'conversation_{conv.id}')
    except Exception:
        pass

    return jsonify({'code': 0, 'message': '消息已发送'}), 200

@notifications_bp.route('/<int:notification_id>/reply', methods=['POST'])
@login_required
def reply_notification(notification_id):
    """房东回复咨询：把回复发送给原通知的发送者"""
    notification = Notification.query.get(notification_id)
    if not notification:
        return jsonify({'code': 404, 'message': '通知不存在'}), 404

    # 只有通知接收者（房东）能回复
    if notification.recipient_id != current_user.id:
        return jsonify({'code': 403, 'message': '没有权限回复'}), 403

    data = request.get_json(silent=True) or request.form
    message = (data.get('message') or '').strip()
    if not message:
        return jsonify({'code': 400, 'message': '回复内容不能为空'}), 400

    # 原发送者可能为空（系统通知），不能回复
    if not notification.sender_id:
        return jsonify({'code': 400, 'message': '无法回复系统通知'}), 400

    # 发起新的通知给原发送者
    from app.services.notification_service import NotificationService
    notif = NotificationService.create_notification(
        recipient_id=notification.sender_id,
        sender_id=current_user.id,
        notification_type='consultation_reply',
        title='房东回复了您的咨询',
        message=message,
        related_id=notification.related_id,
        related_type=notification.related_type
    )

    conv = None
    msg = None
    if notif:
        # 同步写入会话消息，便于双方在「会话」中查看完整聊天记录
        try:
            from app.models import Conversation, Message
            listing_id = notification.related_id
            if listing_id and notification.related_type and notification.related_type.lower() == 'listing':
                listing = Listing.query.get(listing_id)
                if listing and notification.sender_id:
                    conv = Conversation.query.filter_by(
                        listing_id=listing.id,
                        landlord_id=listing.landlord_id,
                        tenant_id=notification.sender_id,
                    ).first()
                    if not conv:
                        conv = Conversation(
                            listing_id=listing.id,
                            landlord_id=listing.landlord_id,
                            tenant_id=notification.sender_id,
                        )
                        db.session.add(conv)
                        db.session.flush()
                    msg = Message(
                        conversation_id=conv.id,
                        sender_id=current_user.id,
                        content=message,
                    )
                    db.session.add(msg)
                    conv.last_message_at = msg.created_at
                    db.session.commit()
        except Exception:
            db.session.rollback()

    # 实时推送（如果 SocketIO 可用）
    try:
        from app.extensions import socketio
        if socketio is not None and notif:
            # 推送给用户的通知
            payload = {
                'type': 'consultation_reply',
                'data': {
                    'id': notif.id,
                    'title': notif.title,
                    'message': notif.message,
                    'related_id': notif.related_id,
                    'created_at': notif.created_at.isoformat()
                }
            }
            socketio.emit('notification', payload, room=f'user_{notification.sender_id}')
            
            # 推送到会话房间（用于房源详情页聊天）
            if conv and msg:
                conv_payload = {
                    'id': msg.id,
                    'conversation_id': conv.id,
                    'sender_id': msg.sender_id,
                    'content': msg.content,
                    'is_read': msg.is_read,
                    'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S') if msg.created_at else ''
                }
                socketio.emit('new_message', conv_payload, room=f'conversation_{conv.id}')
    except Exception:
        pass

    if notif:
        return jsonify({'code': 0, 'message': '回复已发送'}), 200
    return jsonify({'code': 500, 'message': '发送失败'}), 500
