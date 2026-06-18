#!/usr/bin/env python
"""
简单更新脚本：为现有用户补充缺失的必填字段
"""
from app import create_app
from app.extensions import db
from app.models import User
from sqlalchemy import text

app = create_app()
with app.app_context():
    print("="*60)
    print("  简单更新用户数据库")
    print("="*60)
    
    try:
        # 检查现有用户
        print("\n检查现有用户...")
        users = User.query.all()
        print(f"找到 {len(users)} 个用户")
        
        # 为缺失字段的用户补充信息
        updated_count = 0
        for user in users:
            need_update = False
            
            if not user.real_name:
                user.real_name = user.username or "未命名用户"
                need_update = True
                
            if not user.gender:
                user.gender = "男"
                need_update = True
                
            if not user.id_card:
                # 生成一个默认的身份证号
                user.id_card = "11010119900101" + str(user.id).zfill(4)
                need_update = True
                
            if not user.phone:
                user.phone = "138" + str(10000000 + user.id)
                need_update = True
            
            if need_update:
                updated_count += 1
                print(f"  - 更新用户: {user.username}")
        
        if updated_count > 0:
            db.session.commit()
            print(f"\n成功更新了 {updated_count} 个用户")
        else:
            print("\n所有用户信息完整，无需更新")
        
        # 验证
        print("\n验证结果...")
        all_users = User.query.all()
        print(f"用户总数: {len(all_users)}")
        print("\n用户列表:")
        for u in all_users:
            print(f"  - {u.username} | {u.real_name} | {u.phone} | {u.id_card}")
            
        print("\n" + "="*60)
        print("  更新完成！现在可以正常使用了！")
        print("="*60)
        
    except Exception as e:
        db.session.rollback()
        print(f"\n更新过程出错: {str(e)}")
        print("\n提示：如果错误严重，请考虑运行 init_db_simple.py 重新初始化")
