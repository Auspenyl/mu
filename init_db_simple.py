
#!/usr/bin/env python
"""
MySQL 数据库初始化脚本：
- 创建所有数据表（基于 Flask-SQLAlchemy 模型）
- 插入测试数据（包括多个房东、房源等）
"""
from app import create_app
from app.extensions import db
from app.models import User, Listing, ListingImage, Review, Post, Comment
from datetime import datetime, timedelta

app = create_app()

with app.app_context():
    print("="*60)
    print("  正在初始化数据库 (Smart Rental)...")
    print("="*60)
    
    # 先创建所有表
    print("\n  创建所有数据表...")
    db.create_all()
    print("  数据表创建完毕！")
    
    # 清空现有数据，防止重复
    print("\n  清空旧数据...")
    db.session.query(Comment).delete()
    db.session.query(Post).delete()
    db.session.query(Review).delete()
    db.session.query(ListingImage).delete()
    db.session.query(Listing).delete()
    db.session.query(User).delete()
    try:
        from app.models import SystemConfig
        db.session.query(SystemConfig).delete()
    except Exception as e:
        print("未找到SystemConfig", e)
    db.session.commit()
    print("  旧数据已清空！")
    
    print("\n  创建系统配置...")
    from app.models import SystemConfig
    invite_code_config = SystemConfig(key='landlord_invite_code', value='LANDLORD123', description='房东注册邀请码')
    db.session.add(invite_code_config)
    db.session.commit()
    print("  系统配置创建完毕！默认房东邀请码为 LANDLORD123")
    
    # 创建用户
    print("\n  创建测试用户...")
    
    # 管理员
    admin = User(
        username='admin',
        email='admin@example.com',
        phone='13800000000',
        real_name='王建国',
        gender='男',
        id_card='110101198001011234',  # 真实格式身份证号
        role='admin',
        is_active=True
    )
    admin.set_password('admin123')
    db.session.add(admin)
    
    # 房东 1
    landlord1 = User(
        username='landlord1',
        email='landlord1@example.com',
        phone='13900000001',
        real_name='张伟',
        gender='男',
        id_card='310101198505051234',  # 上海身份证号
        role='landlord',
        is_active=True
    )
    landlord1.set_password('123456')
    db.session.add(landlord1)
    
    # 房东 2
    landlord2 = User(
        username='landlord2',
        email='landlord2@example.com',
        phone='13900000002',
        real_name='李娜',
        gender='女',
        id_card='330106198808084321',  # 杭州身份证号
        role='landlord',
        is_active=True
    )
    landlord2.set_password('123456')
    db.session.add(landlord2)
    
    # 租客 1
    tenant1 = User(
        username='tenant1',
        email='tenant1@example.com',
        phone='13700000001',
        real_name='王小明',
        gender='男',
        id_card='310101199503031111',
        role='tenant',
        is_active=True
    )
    tenant1.set_password('123456')
    db.session.add(tenant1)
    
    # 租客 2
    tenant2 = User(
        username='tenant2',
        email='tenant2@example.com',
        phone='13700000002',
        real_name='赵丽',
        gender='女',
        id_card='310101199606062222',
        role='tenant',
        is_active=True
    )
    tenant2.set_password('123456')
    db.session.add(tenant2)
    
    # 租客 3
    tenant3 = User(
        username='tenant3',
        email='tenant3@example.com',
        phone='13700000003',
        real_name='周杰',
        gender='男',
        id_card='110105199404043333',
        role='tenant',
        is_active=True
    )
    tenant3.set_password('123456')
    db.session.add(tenant3)
    
    # 租客 4
    tenant4 = User(
        username='tenant4',
        email='tenant4@example.com',
        phone='13700000004',
        real_name='吴倩',
        gender='女',
        id_card='440104199707074444',
        role='tenant',
        is_active=True
    )
    tenant4.set_password('123456')
    db.session.add(tenant4)
    
    db.session.commit()
    print("  测试用户创建完毕！")
    
    # 现在创建房源 - 分为两个房东
    print("\n  正在导入测试房源数据...")
    
    # 房源列表
    listings_data = [
        # 房东 1 的房源
        {
            'landlord_id': landlord1.id,
            'title': '浦东新区世纪大道55号 精装两室 朝南',
            'description': '房间宽敞明亮，采光很好，家具家电齐全，拎包即住。靠近地铁2号线，交通便利。',
            'district': '上海-浦东新区',
            'address': '世纪大道55号',
            'house_type': '两室一厅',
            'price': 3500,
            'area_size': 75,
            'deposit': 7000,
            'decoration': '精装修',
            'status': 'available'
        },
        {
            'landlord_id': landlord1.id,
            'title': '徐汇区衡山路 高档复式 精装修',
            'description': '复式结构，楼下客厅餐厅，楼上卧室浴室。装修豪华，设施齐全。近地铁1号线，周边配套完善。',
            'district': '上海-徐汇区',
            'address': '衡山路238号',
            'house_type': '三室两厅',
            'price': 5500,
            'area_size': 120,
            'deposit': 11000,
            'decoration': '豪华装修',
            'status': 'available'
        },
        {
            'landlord_id': landlord1.id,
            'title': '静安区中山北路 温馨一室 新装修',
            'description': '全新装修，家具家电齐全，采光充足，安静舒适。靠近商业街，生活便利。',
            'district': '上海-静安区',
            'address': '中山北路999号',
            'house_type': '一室一厅',
            'price': 2200,
            'area_size': 45,
            'deposit': 4400,
            'decoration': '精装修',
            'status': 'available'
        },
        {
            'landlord_id': landlord1.id,
            'title': '黄浦区外滩 豪华四室 直望浦江',
            'description': '黄浦江景观房，四室两厅两卫，设施豪华。客厅宽敞，阳台视野开阔。近黄浦江滨水公园。',
            'district': '上海-黄浦区',
            'address': '外滩15号',
            'house_type': '四室两厅',
            'price': 8000,
            'area_size': 180,
            'deposit': 16000,
            'decoration': '豪华装修',
            'status': 'available'
        },
        {
            'landlord_id': landlord1.id,
            'title': '长宁区愚园路 精装两室 靠近地铁',
            'description': '靠近地铁2号线，步行5分钟可达。装修精细，采光好，配套齐全。周边有咖啡馆、超市等。',
            'district': '上海-长宁区',
            'address': '愚园路365号',
            'house_type': '两室一厅',
            'price': 4000,
            'area_size': 80,
            'deposit': 8000,
            'decoration': '精装修',
            'status': 'available'
        },
        
        # 房东 2 的房源
        {
            'landlord_id': landlord2.id,
            'title': '杨浦区五角场 学生公寓 性价比高',
            'description': '靠近复旦大学，适合在校学生或上班族。简约装修，家具齐全，性价比很高。',
            'district': '上海-杨浦区',
            'address': '四平路1239号',
            'house_type': '一室一厅',
            'price': 1800,
            'area_size': 35,
            'deposit': 3600,
            'decoration': '简装修',
            'status': 'available'
        },
        {
            'landlord_id': landlord2.id,
            'title': '杭州上城区 断桥旁 精装一室',
            'description': '距离西湖很近，步行即可到达断桥。现代简约装修，设施完善，旅游和居住都很方便。',
            'district': '杭州-上城区',
            'address': '龙井路8号',
            'house_type': '一室一厅',
            'price': 2800,
            'area_size': 50,
            'deposit': 5600,
            'decoration': '精装修',
            'status': 'available'
        },
        {
            'landlord_id': landlord2.id,
            'title': '北京朝阳区CBD 高档两室 写字楼旁',
            'description': '坐落在CBD核心区域，靠近国贸、建国门等写字楼。装修高档，楼下商场超市应有尽有。',
            'district': '北京-朝阳区',
            'address': '建国路112号',
            'house_type': '两室一厅',
            'price': 5200,
            'area_size': 85,
            'deposit': 10400,
            'decoration': '高档装修',
            'status': 'available'
        },
        {
            'landlord_id': landlord2.id,
            'title': '深圳南山区高新园 高端两室 公寓式',
            'description': '靠近深圳湾，现代公寓式房源。室内装修精细，各种生活配套齐全，适合租住。',
            'district': '深圳-南山区',
            'address': '南海大道2038号',
            'house_type': '两室一厅',
            'price': 4800,
            'area_size': 88,
            'deposit': 9600,
            'decoration': '高档装修',
            'status': 'available'
        },
        {
            'landlord_id': landlord2.id,
            'title': '广州天河区 高档公寓 全新装修',
            'description': '靠近天河CBD，小区配套完善，有健身房、游泳池等。房间宽敞明亮，拎包即住。',
            'district': '广州-天河区',
            'address': '体育西路456号',
            'house_type': '两室一厅',
            'price': 3800,
            'area_size': 82,
            'deposit': 7600,
            'decoration': '全新装修',
            'status': 'available'
        },
    ]
    
    # 插入房源
    for listing_item in listings_data:
        listing = Listing(**listing_item)
        listing.created_at = datetime.utcnow()
        listing.updated_at = datetime.utcnow()
        db.session.add(listing)
    
    db.session.commit()
    
    print(f"  成功导入 {len(listings_data)} 条房源数据！")
    listings_by_landlord1 = Listing.query.filter(Listing.landlord_id == landlord1.id).count()
    listings_by_landlord2 = Listing.query.filter(Listing.landlord_id == landlord2.id).count()
    print(f"   - 属于 landlord1(张房东): {listings_by_landlord1} 套")
    print(f"   - 属于 landlord2(李房东): {listings_by_landlord2} 套")
    
    # 查询验证
    print("\n" + "="*60)
    print("  验证数据导入结果：")
    print("="*60)
    
    users = User.query.all()
    print(f"\n  用户总数：{len(users)}")
    for user in users:
        role_label = {'admin': '管理员', 'landlord': '房东', 'tenant': '租客'}
        print(f"   - {user.username} ({role_label[user.role]}) | id={user.id}")
    
    all_listings = Listing.query.all()
    print(f"\n  房源总数：{len(all_listings)}")
    print(f"   - landlord1 拥有: {listings_by_landlord1} 套")
    print(f"   - landlord2 拥有: {listings_by_landlord2} 套")
    
    print("\n  数据库初始化完成！现在你可以登录了！")
    print("   账号密码如下：")
    print("   admin/admin123 (王建国-管理员)")
    print("   landlord1/123456 (张伟-房东)")
    print("   landlord2/123456 (李娜-房东)")
    print("   tenant1/123456 (王小明-租客)")
    print("   tenant2/123456 (赵丽-租客)")
    print("   tenant3/123456 (周杰-租客)")
    print("   tenant4/123456 (吴倩-租客)")
