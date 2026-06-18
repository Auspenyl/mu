from . import search
from flask import request, jsonify
from app.models.leasing import Listing
from app.extensions import db

@search.route('/search', methods=['GET'])
def search_listings():
    """智能搜索房源"""
    # 获取搜索参数
    keyword = request.args.get('query', '')
    district = request.args.get('district', '')
    house_type = request.args.get('house_type', '')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)

    # 基础查询：只查可租房源
    query = Listing.query.filter_by(status='available')

    # 多条件筛选
    if keyword:
        query = query.filter(
            Listing.title.ilike(f'%{keyword}%') | 
            Listing.description.ilike(f'%{keyword}%')
        )
    if district:
        query = query.filter(Listing.district == district)
    if house_type:
        query = query.filter(Listing.house_type == house_type)
    if min_price is not None:
        query = query.filter(Listing.price >= min_price)
    if max_price is not None:
        query = query.filter(Listing.price <= max_price)

    listings = query.all()
    
    # 构造返回数据
    result = []
    for item in listings:
        result.append({
            'id': item.id,
            'title': item.title,
            'address': item.address,
            'district': item.district,
            'house_type': item.house_type,
            'price': float(item.price),
            'description': item.description,
            'status': item.status,
            'files': [img.image_url for img in item.images]  # 图片/3D模型
        })

    return jsonify(result)