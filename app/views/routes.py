from . import views
from flask import render_template, redirect, url_for, flash
from flask_login import login_required, current_user


def _serialize_listing_comments(user_id, limit=20):
    from app.models import Review, Listing, User

    rows = Review.query.filter_by(tenant_id=user_id).order_by(Review.created_at.desc()).limit(limit).all()
    if not rows:
        return []

    listing_ids = {r.listing_id for r in rows}
    listings = Listing.query.filter(Listing.id.in_(listing_ids)).all() if listing_ids else []
    listing_map = {item.id: item for item in listings}

    parent_ids = {r.parent_review_id for r in rows if r.parent_review_id}
    parent_rows = Review.query.filter(Review.id.in_(parent_ids)).all() if parent_ids else []
    parent_author_ids = {r.tenant_id for r in parent_rows}
    parent_authors = User.query.filter(User.id.in_(parent_author_ids)).all() if parent_author_ids else []
    parent_author_map = {u.id: u.username for u in parent_authors}
    parent_row_map = {r.id: r for r in parent_rows}

    return [{
        'listing_id': r.listing_id,
        'listing_title': listing_map[r.listing_id].title if r.listing_id in listing_map else f'房源#{r.listing_id}',
        'comment': r.comment,
        'created_at': r.created_at,
        'reply_target_name': parent_author_map.get(parent_row_map[r.parent_review_id].tenant_id) if r.parent_review_id in parent_row_map else None,
    } for r in rows]


def _serialize_community_comments(user_id, limit=20):
    from app.models import Comment, Post, User

    rows = Comment.query.filter_by(author_id=user_id).order_by(Comment.created_at.desc()).limit(limit).all()
    if not rows:
        return []

    post_ids = {c.post_id for c in rows}
    posts = Post.query.filter(Post.id.in_(post_ids)).all() if post_ids else []
    post_map = {p.id: p for p in posts}

    parent_ids = {c.parent_comment_id for c in rows if c.parent_comment_id}
    parent_rows = Comment.query.filter(Comment.id.in_(parent_ids)).all() if parent_ids else []
    parent_author_ids = {c.author_id for c in parent_rows}
    parent_authors = User.query.filter(User.id.in_(parent_author_ids)).all() if parent_author_ids else []
    parent_author_map = {u.id: u.username for u in parent_authors}
    parent_row_map = {c.id: c for c in parent_rows}

    return [{
        'post_id': c.post_id,
        'post_title': post_map[c.post_id].title if c.post_id in post_map else f'帖子#{c.post_id}',
        'content': c.content,
        'created_at': c.created_at,
        'reply_target_name': parent_author_map.get(parent_row_map[c.parent_comment_id].author_id) if c.parent_comment_id in parent_row_map else None,
    } for c in rows]


@views.route('/login', methods=['GET'])
def login_page():
    """登录页面"""
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    return render_template('login.html')


@views.route('/register', methods=['GET'])
def register_page():
    """注册页面"""
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    return render_template('register.html')


@views.route('/profile', methods=['GET'])
@login_required
def profile_page():
    """用户个人中心页面"""
    return render_template('profile.html', user=current_user)


@views.route('/dashboard/landlord', methods=['GET'])
@login_required
def landlord_dashboard():
    """房东操作页面"""
    if current_user.role != 'landlord':
        flash("权限不足", "danger")
        return redirect(url_for('home'))
    from app.models import Listing, Contract, Appointment
    listings = Listing.query.filter_by(landlord_id=current_user.id).all()
    contracts = Contract.query.filter_by(landlord_id=current_user.id).all()
    appointments = Appointment.query.join(Listing).filter(Listing.landlord_id == current_user.id).all()
    listing_comments = _serialize_listing_comments(current_user.id, limit=20)
    community_comments = _serialize_community_comments(current_user.id, limit=20)
    return render_template(
        'landlord_dashboard.html',
        listings=listings,
        contracts=contracts,
        appointments=appointments,
        listing_comments=listing_comments,
        community_comments=community_comments,
    )


@views.route('/dashboard/landlord/listings', methods=['GET'])
@login_required
def landlord_listings_page():
    """房东房源管理页面"""
    if current_user.role != 'landlord':
        flash("权限不足", "danger")
        return redirect(url_for('home'))

    from app.models import Listing

    listings = Listing.query.filter_by(landlord_id=current_user.id).order_by(Listing.created_at.desc()).all()
    return render_template('landlord_listings.html', listings=listings)


@views.route('/dashboard/user', methods=['GET'])
@login_required
def user_dashboard():
    """普通用户操作页面"""
    if current_user.role != 'tenant':
        flash("权限不足", "danger")
        return redirect(url_for('home'))
    from app.models import Contract, Appointment, Favorite
    contracts = Contract.query.filter_by(tenant_id=current_user.id).all()
    appointments = Appointment.query.filter_by(tenant_id=current_user.id).all()
    favorites = Favorite.query.filter_by(user_id=current_user.id).all()
    listing_comments = _serialize_listing_comments(current_user.id, limit=20)
    community_comments = _serialize_community_comments(current_user.id, limit=20)
    return render_template(
        'user_dashboard.html',
        contracts=contracts,
        appointments=appointments,
        favorites=favorites,
        listing_comments=listing_comments,
        community_comments=community_comments,
    )


@views.route('/favorites', methods=['GET'])
@login_required
def favorites_page():
    """用户我的收藏页面"""
    from app.models import Favorite

    favs = Favorite.query.filter_by(user_id=current_user.id).order_by(Favorite.created_at.desc()).all()
    listings = [f.listing for f in favs if f.listing]

    listings_data = []
    for item in listings:
        listings_data.append({
            'id': item.id,
            'title': item.title,
            'price': float(item.price),
            'district': item.district,
            'address': item.address,
            'house_type': item.house_type,
            'images': [img.image_url for img in item.images]
        })

    return render_template('favorites.html', listings=listings_data)


@views.route('/u/<int:user_id>', methods=['GET'])
def public_profile(user_id):
    """公开主页"""
    from app.models import User, Post, Listing
    user = User.query.get_or_404(user_id)
    posts = Post.query.filter_by(author_id=user.id).order_by(Post.created_at.desc()).all()
    listings = []
    if user.role == 'landlord':
        listings = Listing.query.filter_by(landlord_id=user.id).all()
    listing_comments = _serialize_listing_comments(user.id, limit=30)
    community_comments = _serialize_community_comments(user.id, limit=30)
    return render_template(
        'public_profile.html',
        profile_user=user,
        posts=posts,
        listings=listings,
        listing_comments=listing_comments,
        community_comments=community_comments,
    )


@views.route('/appointments', methods=['GET'])
@login_required
def appointments_page():
    """预约管理页面"""
    return render_template('appointments.html')


@views.route('/contracts', methods=['GET'])
@login_required
def contracts_page():
    """合同管理页面"""
    from app.models import Listing, User, Appointment
    from app.extensions import db

    my_listings = Listing.query.filter_by(landlord_id=current_user.id).order_by(Listing.created_at.desc()).all() if current_user.role == 'landlord' else []
    
    tenants = []
    if current_user.role == 'landlord':
        appointment_tenant_ids = db.session.query(Appointment.tenant_id)\
            .join(Listing, Listing.id == Appointment.listing_id)\
            .filter(Listing.landlord_id == current_user.id)\
            .distinct()\
            .all()
        
        tenant_ids = [tid[0] for tid in appointment_tenant_ids]
        
        if tenant_ids:
            tenants = User.query.filter(User.id.in_(tenant_ids), User.role == 'tenant').all()
    
    return render_template('contracts.html', my_listings=my_listings, tenants=tenants)


@views.route('/contracts/<int:contract_id>', methods=['GET'])
@login_required
def contract_detail_page(contract_id):
    """合同详情页面"""
    from app.models import Contract
    contract = Contract.query.get_or_404(contract_id)
    
    if current_user.id not in [contract.tenant_id, contract.landlord_id] and current_user.role != 'admin':
        from flask import flash, redirect, url_for
        flash('无权限查看该合同', 'danger')
        return redirect(url_for('views.contracts_page'))
    
    return render_template('contract_detail.html', contract=contract)


@views.route('/payments', methods=['GET'])
@login_required
def payments_page():
    """租金支付页面"""
    return render_template('payments.html')

@views.route('/wallet', methods=['GET'])
@login_required
def wallet_page():
    """平台钱包页面"""
    return render_template('wallet.html')

@views.route('/search', methods=['GET'])
def search_page():
    """找房源页面（纯筛选浏览）"""
    return render_template('search_listings.html')

@views.route('/admin', methods=['GET'])
@login_required
def admin_page():
    """管理员后台"""
    if current_user.role != 'admin':
        return redirect(url_for('home'))
    from app.models import User, Listing, Complaint, MaintenanceRequest, Contract
    from app.models.config import SystemConfig
    users = User.query.all()
    listings = Listing.query.all()
    complaints = Complaint.query.all()
    maintenance_requests = MaintenanceRequest.query.order_by(MaintenanceRequest.created_at.desc()).all()
    pending_terminations = Contract.query.filter_by(status='termination_pending').all()
    listing_comments = _serialize_listing_comments(current_user.id, limit=30)
    community_comments = _serialize_community_comments(current_user.id, limit=30)

    invite_config = SystemConfig.query.filter_by(key='landlord_invite_code').first()
    invite_code = invite_config.value if invite_config else 'LANDLORD123'

    return render_template(
        'admin.html',
        users=users,
        listings=listings,
        complaints=complaints,
        maintenance_requests=maintenance_requests,
        pending_terminations=pending_terminations,
        invite_code=invite_code,
        listing_comments=listing_comments,
        community_comments=community_comments,
    )
