"""
全局唯一长 ID 生成器
- 房东ID：固定前缀2026531 + 序号001 = 2026531001
- 用户ID：固定前缀2028406 + 序号001 = 2028406001
- 房源ID：房东ID + "-" + 房源序号 = 2026531001-1
"""
from app.extensions import db
from app.models import User, Listing
from sqlalchemy import func


LANDLORD_PREFIX = "2026531"
TENANT_PREFIX = "2028406"


def generate_user_id(role: str) -> str:
    """
    根据用户角色生成业务 ID
    
    Args:
        role: 用户角色，'landlord' 或 'tenant'
        
    Returns:
        格式化的用户 ID，如 2026531001 或 2028406001
    """
    prefix = LANDLORD_PREFIX if role == 'landlord' else TENANT_PREFIX
    
    # 统计该前缀的现有用户数
    existing_count = db.session.query(
        func.count(User.id)
    ).filter(
        User.public_id.like(f'{prefix}%')
    ).scalar() or 0
    
    # 序号从 001 开始递增
    sequence = str(existing_count + 1).zfill(3)
    return f"{prefix}{sequence}"


def generate_listing_id(landlord_public_id: str, listing_sequence: int = None) -> str:
    """
    根据房东 ID 和房源序号生成房源 ID
    
    Args:
        landlord_public_id: 房东的公开 ID（如 2026531001）
        listing_sequence: 房源序号，如果为 None 则自动计算
        
    Returns:
        格式化的房源 ID，如 2026531001-1
    """
    if listing_sequence is None:
        # 统计该房东的现有房源数
        landlord_id = db.session.query(User.id).filter(
            User.public_id == landlord_public_id
        ).scalar()
        
        if landlord_id is None:
            raise ValueError(f"房东 ID {landlord_public_id} 不存在")
        
        listing_count = db.session.query(
            func.count(Listing.id)
        ).filter(
            Listing.landlord_id == landlord_id
        ).scalar() or 0
        
        listing_sequence = listing_count + 1
    
    return f"{landlord_public_id}-{listing_sequence}"


def get_next_sequence_for_landlord(landlord_public_id: str) -> int:
    """
    获取房东名下下一个房源的序号
    
    Args:
        landlord_public_id: 房东的公开 ID
        
    Returns:
        下一个房源序号
    """
    landlord_id = db.session.query(User.id).filter(
        User.public_id == landlord_public_id
    ).scalar()
    
    if landlord_id is None:
        raise ValueError(f"房东 ID {landlord_public_id} 不存在")
    
    max_sequence = db.session.query(
        func.coalesce(
            func.max(
                func.cast(
                    func.substring_index(Listing.public_id, '-', -1),
                    db.Integer
                )
            ),
            0
        )
    ).filter(
        Listing.landlord_id == landlord_id
    ).scalar()
    
    return max_sequence + 1 if max_sequence else 1


def validate_user_id_format(user_id: str) -> bool:
    """
    验证用户 ID 格式是否正确
    
    Args:
        user_id: 用户 ID 字符串
        
    Returns:
        True 如果格式正确，False 否则
    """
    import re
    # 房东 ID 或用户 ID 格式：7位前缀 + 3位序号
    pattern = r'^(2026531|2028406)\d{3}$'
    return bool(re.match(pattern, user_id))


def validate_listing_id_format(listing_id: str) -> bool:
    """
    验证房源 ID 格式是否正确
    
    Args:
        listing_id: 房源 ID 字符串
        
    Returns:
        True 如果格式正确，False 否则
    """
    import re
    # 房源 ID 格式：房东ID + "-" + 数字序号
    pattern = r'^(2026531|2028406)\d{3}-\d+$'
    return bool(re.match(pattern, listing_id))
