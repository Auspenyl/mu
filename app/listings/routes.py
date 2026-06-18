from . import listings
from flask import request, jsonify, current_app, render_template, redirect, url_for, flash
from app.models.leasing import Listing, ListingImage, Favorite, Review
from app.extensions import db
from app.services.notification_service import notify_review_posted, notify_comment_replied, NotificationService
import os
from werkzeug.utils import secure_filename
from datetime import datetime
from flask_login import login_required, current_user
from app.authorizations import require_landlord_or_admin
from app.models import Conversation, Message
from PIL import Image
import io


def _ordered_flat_reviews(rows):
    """Flat order: root review first, then its replies; groups sorted by newest root."""
    by_id = {r.id: r for r in rows}
    children = {}
    roots = []

    for r in rows:
        if r.parent_review_id and r.parent_review_id in by_id:
            children.setdefault(r.parent_review_id, []).append(r)
        else:
            roots.append(r)

    roots.sort(key=lambda item: item.created_at, reverse=True)
    for key in children:
        children[key].sort(key=lambda item: item.created_at, reverse=True)

    ordered = []

    def append_chain(node):
        ordered.append(node)
        for child in children.get(node.id, []):
            append_chain(child)

    for root in roots:
        append_chain(root)

    return ordered

@listings.route('/listings', methods=['POST'])
@require_landlord_or_admin()
def create_listing():
    """创建房源（支持图片/3D模型上传）- 仅房东和管理员"""

    # ========== 在线咨询 API ==========
    data = request.form

    # 必传参数
    title = data.get('title')
    description = data.get('description')
    price = data.get('price')
    address = data.get('address')
    district = data.get('district')
    house_type = data.get('house_type')
    status = data.get('status', 'available')
    landlord_id = data.get('landlord_id')  # 需要前端传入房东ID，或者从登录状态获取当前用户ID
    # 校验必填项
    if not all([title, description, price, address, district, house_type]):
        return jsonify({'error': '缺少必填参数'}), 400
    # 新增：校验 landlord_id
    if not landlord_id:
        return jsonify({'error': '缺少 landlord_id'}), 400
    
    # 获取房东的 public_id 用于生成房源 ID
    from app.models import User
    landlord = User.query.get(int(landlord_id))
    if not landlord:
        return jsonify({'error': '房东不存在'}), 404
    
    # 生成房源业务 ID
    from app.utils.id_generator import generate_listing_id, get_next_sequence_for_landlord
    listing_sequence = get_next_sequence_for_landlord(landlord.public_id)
    public_id = generate_listing_id(landlord.public_id, listing_sequence)
    
    # 创建房源
    listing = Listing(
        landlord_id=int(landlord_id),  # 房东ID字段
        title=title,
        description=description,
        rent=price,
        address=address,
        area_name=district,
        property_type=house_type,
        status=status,
        public_id=public_id  # 添加业务 ID
    )
    db.session.add(listing)
    db.session.commit()

    # 自动创建上传文件夹
    upload_folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)

    # 处理图片/3D文件
    if 'images' in request.files:
        files = request.files.getlist('images')
        for file in files:
            if file.filename == '':
                continue
            
            # 只处理图片文件（自动生成缩略图）
            filename = secure_filename(file.filename)
            # 唯一文件名，防止覆盖
            unique_name = f"{listing.id}_{int(datetime.now().timestamp())}_{filename}"
            file_path = os.path.join(upload_folder, unique_name)
            
            # 保存原图
            file.save(file_path)
            
            # 如果是图片，自动生成缩略图
            try:
                if filename.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp')):
                    img = Image.open(file_path)
                    
                    # 生成缩略图（300x200）
                    thumb = img.copy()
                    thumb.thumbnail((300, 200), Image.Resampling.LANCZOS)
                    thumb_name = f"thumb_{unique_name}"
                    thumb_path = os.path.join(upload_folder, thumb_name)
                    thumb.save(thumb_path, quality=85, optimize=True)
                    
                    # 压缩原图（优化大小）
                    if img.format in ('JPEG', 'JPG', 'PNG', 'WEBP'):
                        img.save(file_path, quality=85, optimize=True)
            except Exception as e:
                print(f"图片处理失败: {e}")
            
            # 存入数据库
            img_obj = ListingImage(listing_id=listing.id, image_url=unique_name)
            db.session.add(img_obj)

    db.session.commit()
    return jsonify({
        'message': '房源创建成功',
        'listing_id': listing.id,
        'listing_public_id': listing.public_id
    }), 201
# ========== 新增：获取所有房源列表（支持搜索筛选） ==========
@listings.route('/listings', methods=['GET'])
def get_listings():
    """获取所有房源列表（支持按地区、户型、价格筛选）"""
    # 可选查询参数
    district = request.args.get('district')
    house_type = request.args.get('house_type')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    status = request.args.get('status', 'available')  # 默认只显示上架的

    # 构建查询
    query = Listing.query

    if status:
        query = query.filter_by(status=status)
    if district:
        query = query.filter(Listing.district.contains(district))
    if house_type:
        query = query.filter(Listing.house_type.contains(house_type))
    if min_price is not None:
        query = query.filter(Listing.price >= min_price)
    if max_price is not None:
        query = query.filter(Listing.price <= max_price)

    # 按创建时间倒序（最新的在前面）
    listings_result = query.order_by(Listing.created_at.desc()).all()

    result = []
    for item in listings_result:
        # 获取该房源的所有图片
        images = [img.image_url for img in item.images]

        result.append({
            'id': item.id,
            'public_id': item.public_id,
            'title': item.title,
            'description': item.description,
            'price': float(item.price),
            'address': item.address,
            'district': item.district,
            'house_type': item.house_type,
            'status': item.status,
            'landlord_id': item.landlord_id,
            'created_at': item.created_at.strftime('%Y-%m-%d %H:%M:%S') if item.created_at else None,
            'images': images
        })

    return jsonify({
        'total': len(result),
        'listings': result
    }), 200


# ========== 新增：获取单个房源详情 ==========
@listings.route('/listings/<int:id>', methods=['GET'])
def get_listing_detail(id):
    """获取单个房源详情"""
    listing = Listing.query.get_or_404(id)

    images = [img.image_url for img in listing.images]
    
    # 检查当前用户是否收藏
    is_favorited = False
    if current_user.is_authenticated:
        fav = Favorite.query.filter_by(user_id=current_user.id, listing_id=listing.id).first()
        is_favorited = fav is not None

    return jsonify({
        'id': listing.id,
        'public_id': listing.public_id,
        'title': listing.title,
        'description': listing.description,
        'price': float(listing.price),
        'address': listing.address,
        'district': listing.district,
        'house_type': listing.house_type,
        'status': listing.status,
        'landlord_id': listing.landlord_id,
        'created_at': listing.created_at.strftime('%Y-%m-%d %H:%M:%S') if listing.created_at else None,
        'images': images,
        'is_favorited': is_favorited
    }), 200
# ========== 新增：修改房源状态（上架/下架） ==========
@listings.route('/listings/<int:id>/status', methods=['PUT', 'POST'])
@login_required
def update_listing_status(id):
    """修改房源状态:available(上架)/ unavailable(下架)"""
    data = request.get_json() or request.form
    new_status = data.get('status')

    if new_status not in ['available', 'unavailable']:
        return jsonify({'error': '状态只能是 available(上架)或 unavailable(下架)'}), 400

    listing = Listing.query.get_or_404(id)
    
    if current_user.id != listing.landlord_id and current_user.role != 'admin':
        return jsonify({'error': '无权限操作'}), 403
        
    listing.status = new_status
    db.session.commit()

    if request.form:
        return redirect(url_for('listings.listing_detail_page', id=id))

    return jsonify({
        'message': '状态更新成功',
        'listing_id': id,
        'status': new_status
    }), 200


# ========== 新增：删除房源 ==========
@listings.route('/listings/<int:id>', methods=['DELETE', 'POST'])
@login_required
def delete_listing(id):
    """删除房源（连带删除图片记录和文件）"""
    listing = Listing.query.get_or_404(id)

    # 只有房东本人或管理员才能删除
    if current_user.id != listing.landlord_id and current_user.role != 'admin':
        return jsonify({'error': '无权限操作'}), 403

    # 删除关联的图片文件
    upload_folder = current_app.config['UPLOAD_FOLDER']
    for img in listing.images:
        file_path = os.path.join(upload_folder, img.image_url)
        if os.path.exists(file_path):
            os.remove(file_path)

    # 删除数据库记录（图片记录会自动级联删除）
    db.session.delete(listing)
    db.session.commit()

    if request.method == 'POST':
        flash('房源已成功删除', 'success')
        return redirect(url_for('home'))

    return jsonify({
        'message': '房源删除成功',
        'listing_id': id
    }), 200

# ========== 新增：渲染房源详情页面 ==========
@listings.route('/listings/<int:id>/detail', methods=['GET'])
def listing_detail_page(id):
    """渲染房源详情页面"""
    listing = Listing.query.get_or_404(id)
    
    # 检查收藏状态
    is_favorited = False
    if current_user.is_authenticated:
        is_favorited = Favorite.query.filter_by(user_id=current_user.id, listing_id=id).first() is not None

    # 同级展示全部评价，reply 关系仅用于显示“回复对象”
    reviews = Review.query.filter_by(listing_id=id).all()
    reviews = _ordered_flat_reviews(reviews)
    user_ids = {r.tenant_id for r in reviews}
    from app.models import User
    users = User.query.filter(User.id.in_(user_ids)).all() if user_ids else []
    user_map = {u.id: u for u in users}
    review_map = {r.id: r for r in reviews}

    reviews_data = [{
        'id': r.id,
        'tenant_name': user_map[r.tenant_id].username if r.tenant_id in user_map else '匿名用户',
        'author_id': r.tenant_id,
        'rating': r.rating,
        'comment': r.comment,
        'parent_review_id': r.parent_review_id,
        'reply_target_name': user_map[review_map[r.parent_review_id].tenant_id].username if r.parent_review_id in review_map and review_map[r.parent_review_id].tenant_id in user_map else None,
        'is_reply': r.parent_review_id is not None,
        'created_at': r.created_at.strftime('%Y-%m-%d %H:%M:%S')
    } for r in reviews]

    # 格式化数据传给模板
    listing_data = {
        'id': listing.id,
        'public_id': listing.public_id,
        'landlord_public_id': listing.landlord.public_id if listing.landlord else None,
        'title': listing.title,
        'description': listing.description,
        'price': float(listing.price),
        'address': listing.address,
        'district': listing.district,
        'house_type': listing.house_type,
        'status': listing.status,
        'landlord_id': listing.landlord_id,
        'created_at': listing.created_at.strftime('%Y-%m-%d %H:%M:%S') if listing.created_at else None,
        'images': [img.image_url for img in listing.images],
        'is_favorited': is_favorited,
        'reviews': reviews_data
    }
    
    return render_template('listing_detail.html', listing=listing_data)
# ========== 新增：渲染发布房源页面 ==========
@listings.route('/listings/create', methods=['GET'])
def create_listing_page():
    """渲染发布房源表单页面"""
    return render_template('create_listing.html')

# ========== 收藏房源 API ==========
@listings.route('/listings/<int:id>/favorite', methods=['POST'])
@login_required
def add_favorite(id):
    """收藏房源"""
    existing = Favorite.query.filter_by(user_id=current_user.id, listing_id=id).first()
    if existing:
        return jsonify({'message': '已经收藏过该房源'}), 400
    
    fav = Favorite(user_id=current_user.id, listing_id=id)
    db.session.add(fav)
    db.session.commit()
    return jsonify({'message': '收藏成功'}), 200

@listings.route('/listings/<int:id>/favorite', methods=['DELETE'])
@login_required
def remove_favorite(id):
    """取消收藏"""
    fav = Favorite.query.filter_by(user_id=current_user.id, listing_id=id).first_or_404()
    db.session.delete(fav)
    db.session.commit()
    return jsonify({'message': '取消收藏成功'}), 200

@listings.route('/api/favorites', methods=['GET'])
@login_required
def get_favorites():
    """获取我的收藏列表"""
    favorites = Favorite.query.filter_by(user_id=current_user.id).order_by(Favorite.created_at.desc()).all()
    result = []
    for fav in favorites:
        item = fav.listing
        result.append({
            'favorite_id': fav.id,
            'listing_id': item.id,
            'listing_public_id': item.public_id,
            'title': item.title,
            'price': float(item.price),
            'address': item.address,
            'district': item.district,
            'house_type': item.house_type,
            'images': [img.image_url for img in item.images],
            'created_at': fav.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    return jsonify({'favorites': result}), 200


# ========== 在线咨询 API ==========
@listings.route('/listings/<int:id>/consult', methods=['POST'])
@login_required
def consult_listing(id):
    """向房东发送在线咨询消息（以通知形式存储）"""
    listing = Listing.query.get_or_404(id)

    # 不能给自己发咨询
    if current_user.id == listing.landlord_id:
        return jsonify({'error': '不能向自己发送咨询'}), 400

    data = request.get_json(silent=True) or request.form
    message = (data.get('message') or '').strip()
    if not message:
        return jsonify({'error': '消息不能为空'}), 400

    # 创建通知，供房东在通知中心查看
    notif = NotificationService.create_notification(
        recipient_id=listing.landlord_id,
        sender_id=current_user.id,
        notification_type='consultation',
        title='房源在线咨询',
        message=message,
        related_id=listing.id,
        related_type='Listing'
    )

    # 实时推送（如果 SocketIO 可用）
    try:
        from app.extensions import socketio
        if socketio is not None and notif:
            payload = {
                'type': 'consultation',
                'data': {
                    'id': notif.id,
                    'title': notif.title,
                    'message': notif.message,
                    'related_id': notif.related_id,
                    'created_at': notif.created_at.isoformat()
                }
            }
            socketio.emit('notification', payload, room=f'user_{listing.landlord_id}')
    except Exception:
        pass

    # 同时把咨询作为会话消息落库（按房源聚合），并推送到会话房间
    try:
        # 使用长期会话标识：按 listing + landlord + tenant 唯一查找/创建
        conv = Conversation.query.filter_by(listing_id=listing.id, landlord_id=listing.landlord_id, tenant_id=current_user.id).first()
        if not conv:
            conv = Conversation(listing_id=listing.id, landlord_id=listing.landlord_id, tenant_id=current_user.id, last_message_at=None)
            db.session.add(conv)
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()
                conv = Conversation.query.filter_by(listing_id=listing.id, landlord_id=listing.landlord_id, tenant_id=current_user.id).first()

        msg = Message(conversation_id=conv.id, sender_id=current_user.id, content=message, created_at=datetime.utcnow())
        db.session.add(msg)
        conv.last_message_at = msg.created_at
        db.session.commit()

        try:
            from app.extensions import socketio as _socketio
            if _socketio is not None:
                payload = {
                    'id': msg.id,
                    'conversation_id': conv.id,
                    'sender_id': msg.sender_id,
                    'content': msg.content,
                    'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
                }
                _socketio.emit('new_message', payload, room=f'conversation_{conv.id}')
        except Exception:
            pass
    except Exception:
        # 忽略会话持久化错误（通知已创建仍视为成功）
        pass

    if notif:
        return jsonify({'message': '咨询已发送'}), 200
    else:
        return jsonify({'error': '发送咨询失败'}), 500

# ========== 房源评价 API ==========
@listings.route('/listings/<int:id>/reviews', methods=['POST'])
@login_required
def add_review(id):
    """添加评价（支持回复某条评价）"""
    json_data = request.get_json(silent=True)
    data = json_data if json_data is not None else request.form
    reply_to_id_raw = data.get('reply_to_id')
    rating_raw = data.get('rating')

    try:
        reply_to_id = int(reply_to_id_raw) if reply_to_id_raw not in (None, '', 'null') else None
    except (TypeError, ValueError):
        return jsonify({'error': 'reply_to_id 无效'}), 400

    try:
        rating = int(rating_raw) if rating_raw not in (None, '', 'null') else None
    except (TypeError, ValueError):
        return jsonify({'error': '评分格式无效'}), 400

    comment = (data.get('comment') or '').strip()

    if not comment:
        return jsonify({'error': '评论内容不能为空'}), 400

    listing = Listing.query.get_or_404(id)

    parent_review_id = None
    if reply_to_id:
        parent_review = Review.query.filter_by(id=reply_to_id, listing_id=listing.id).first()
        if not parent_review:
            return jsonify({'error': '回复目标不存在'}), 404
        parent_review_id = parent_review.id
        rating = 0
    else:
        if not rating or not isinstance(rating, int) or rating < 1 or rating > 5:
            return jsonify({'error': '请提供1-5之间的有效评分'}), 400

    review = Review(
        tenant_id=current_user.id,
        listing_id=listing.id,
        rating=rating,
        comment=comment,
        parent_review_id=parent_review_id,
        is_landlord_reply=(current_user.id == listing.landlord_id)
    )
    db.session.add(review)
    db.session.commit()

    # 发送通知
    if parent_review_id:
        # 这是对某条评价的回复，通知原评价作者
        parent_review = Review.query.get(parent_review_id)
        if parent_review and parent_review.tenant_id != current_user.id:
            notify_comment_replied(listing.id, parent_review.tenant_id, current_user.username)
    else:
        # 这是新的评价，如果是租客评价则通知房东，如果是房东回复则通知租客
        if not current_user.id == listing.landlord_id:
            # 租客评价了房源，通知房东
            notify_review_posted(review.id, listing.landlord_id, current_user.username)

    return jsonify({'message': '回复成功' if parent_review_id else '评价成功', 'review_id': review.id}), 201

@listings.route('/listings/<int:id>/reviews', methods=['GET'])
def get_reviews(id):
    """获取房源评价"""
    listing = Listing.query.get_or_404(id)
    reviews = Review.query.filter_by(listing_id=listing.id).order_by(Review.created_at.asc()).all()
    
    result = []
    for r in reviews:
        result.append({
            'id': r.id,
            'tenant_id': r.tenant_id,
            'tenant_name': r.tenant.username if r.tenant else '匿名用户',
            'rating': r.rating,
            'comment': r.comment,
            'parent_review_id': r.parent_review_id,
            'reply_target_name': r.parent_review.tenant.username if r.parent_review and r.parent_review.tenant else None,
            'created_at': r.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
        
    return jsonify({'total': len(result), 'reviews': result}), 200


# ========== 新增：房源评论回复 API ==========
@listings.route('/listings/<int:listing_id>/reviews/<int:review_id>/reply', methods=['POST'])
@login_required
def reply_review(listing_id, review_id):
    """兼容旧接口：对房源评论进行回复"""
    parent_review = Review.query.filter_by(id=review_id, listing_id=listing_id).first_or_404()
    listing = parent_review.listing

    data = request.get_json(silent=True) or request.form
    reply_comment = (data.get('comment') or '').strip()
    
    if not reply_comment:
        return jsonify({'error': '回复内容不能为空'}), 400
    
    # 创建回复评论
    reply = Review(
        tenant_id=current_user.id,
        listing_id=listing_id,
        rating=0,  # 回复不需要评分
        comment=reply_comment,
        parent_review_id=review_id,
        is_landlord_reply=(current_user.id == listing.landlord_id)
    )
    
    db.session.add(reply)
    db.session.commit()
    
    return jsonify({
        'message': '回复成功',
        'reply_id': reply.id
    }), 201


@listings.route('/listings/<int:listing_id>/reviews/<int:review_id>/replies', methods=['GET'])
def get_review_replies(listing_id, review_id):
    """兼容旧接口：获取某条评论的直接回复"""
    Review.query.filter_by(id=review_id, listing_id=listing_id).first_or_404()
    replies = Review.query.filter_by(parent_review_id=review_id).order_by(Review.created_at.asc()).all()
    
    result = []
    for r in replies:
        result.append({
            'id': r.id,
            'author_id': r.tenant_id,
            'author_name': r.tenant.username if r.tenant else '房东',
            'is_landlord_reply': r.is_landlord_reply,
            'comment': r.comment,
            'created_at': r.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    return jsonify({'total': len(result), 'replies': result}), 200


@listings.route('/reviews/<int:review_id>', methods=['DELETE'])
@login_required
def delete_review(review_id):
    """删除评论 - 只能删除自己的或管理员删除任何评论"""
    from app.authorizations import require_review_owner
    review = Review.query.get_or_404(review_id)
    
    # 权限检查
    if current_user.id != review.tenant_id and current_user.role != 'admin':
        return jsonify({'error': '您无权删除此评论'}), 403
    
    db.session.delete(review)
    db.session.commit()
    
    return jsonify({'message': '评论删除成功'}), 200