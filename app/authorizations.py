from functools import wraps

from flask import jsonify
from flask_login import current_user


LOGIN_REQUIRED_ERROR = '您需要登录才能进行此操作'
FORBIDDEN_LISTING_ERROR = '您无权操作此房源'
FORBIDDEN_REVIEW_ERROR = '您无权操作此评论'
FORBIDDEN_COMMENT_ERROR = '您无权操作此评论'
FORBIDDEN_POST_ERROR = '您无权操作此帖子'


def _require_resource_owner(resource_id_name, resource_loader, owner_attr, error_message):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({'error': LOGIN_REQUIRED_ERROR}), 401

            resource_id = kwargs.get(resource_id_name)
            if resource_id is None and args:
                resource_id = args[0]

            resource = resource_loader(resource_id)
            if getattr(resource, owner_attr) != current_user.id and current_user.role != 'admin':
                return jsonify({'error': error_message}), 403

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def require_role(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({'error': LOGIN_REQUIRED_ERROR}), 401

            if current_user.role not in allowed_roles:
                role_desc = {
                    'tenant': '租客',
                    'landlord': '房东',
                    'admin': '管理员',
                }
                required_roles = ' 或 '.join(str(role_desc.get(role, role)) for role in allowed_roles)
                return jsonify({'error': f'您需要使用 {required_roles} 账户登录'}), 403

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def require_tenant():
    return require_role('tenant')


def require_landlord():
    return require_role('landlord')


def require_landlord_or_admin():
    return require_role('landlord', 'admin')


def require_admin():
    return require_role('admin')


def require_listing_owner():
    from app.models.leasing import Listing

    return _require_resource_owner(
        'listing_id',
        lambda listing_id: Listing.query.get_or_404(listing_id),
        'landlord_id',
        FORBIDDEN_LISTING_ERROR,
    )


def require_review_owner():
    from app.models.leasing import Review

    return _require_resource_owner(
        'review_id',
        lambda review_id: Review.query.get_or_404(review_id),
        'tenant_id',
        FORBIDDEN_REVIEW_ERROR,
    )


def require_comment_owner():
    from app.models.community import Comment

    return _require_resource_owner(
        'comment_id',
        lambda comment_id: Comment.query.get_or_404(comment_id),
        'author_id',
        FORBIDDEN_COMMENT_ERROR,
    )


def require_post_owner():
    from app.models.community import Post

    return _require_resource_owner(
        'post_id',
        lambda post_id: Post.query.get_or_404(post_id),
        'author_id',
        FORBIDDEN_POST_ERROR,
    )
