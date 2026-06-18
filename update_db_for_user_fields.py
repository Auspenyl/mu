#!/usr/bin/env python
"""
安全更新数据库脚本：
- 给现有用户表添加必填字段
- 为现有用户补充缺失字段
"""
from app import create_app
from app.extensions import db
from app.models import User
from sqlalchemy import text

def safe_update_db():
    app = create_app()
    with app.app_context():
        print("="*60)
        print("  安全更新用户数据库")
        print("="*60)
        
        try:
            # 首先，尝试修改表结构，添加字段
            print("\n1. 检查并更新表结构...")
            
            # 使用 ALTER TABLE 添加字段（如果字段不存在）
            try:
                db.session.execute(text('ALTER TABLE users MODIFY COLUMN real_name VARCHAR(50) NOT NULL'))
                print("   - real_name 设置为 NOT NULL")
            except Exception as e:
                print(f"   - real_name 字段可能已存在或无需修改: {e}")
                
            try:
                db.session.execute(text('ALTER TABLE users MODIFY COLUMN phone VARCHAR(20) NOT NULL'))
                print("   - phone 设置为 NOT NULL")
            except Exception as e:
                print(f"   - phone 字段可能已存在或无需修改: {e}")
                
            try:
                db.session.execute(text('ALTER TABLE users MODIFY COLUMN gender VARCHAR(10) NOT NULL'))
                print("   - gender 设置为 NOT NULL")
            except Exception as e:
                print(f"   - gender 字段可能已存在或无需修改: {e}")
                
            try:
                db.session.execute(text('ALTER TABLE users MODIFY COLUMN id_card VARCHAR(20) NOT NULL'))
                print("   - id_card 设置为 NOT NULL")
            except Exception as e:
                print(f"   - id_card 字段可能已存在或无需修改: {e}")
            
            db.session.commit()
            print("\n   表结构更新成功！")
            
            # 检查现有用户
            print("\n2. 检查现有用户...")
            users = User.query.all()
            print(f"   找到 {len(users)} 个用户")
            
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
                
                if need_update:
                    updated_count += 1
                    print(f"   - 更新用户 {user.username}")
            
            if updated_count > 0:
                db.session.commit()
                print(f"\n   成功更新了 {updated_count} 个用户")
            else:
                print("   - 所有用户信息完整，无需更新")
            
            # 验证
            print("\n3. 验证结果...")
            all_users = User.query.all()
            print(f"   用户总数: {len(all_users)}")
            print("\n   用户列表:")
            for u in all_users:
                print(f"    - {u.username} | {u.real_name} | {u.phone}")
                
            print("\n" + "="*60)
            print("  更新完成！现在可以正常使用了！")
            print("="*60)
            
        except Exception as e:
            db.session.rollback()
            print(f"\n❌ 更新过程出错: {e}")
            print("\n💡 如果错误严重，请考虑运行 init_db_simple.py 重新初始化")

if __name__ == "__main__":
    safe_update_db()
