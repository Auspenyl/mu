#!/usr/bin/env python
"""
安全数据库迁移脚本 - 不会删除任何数据
只添加新字段，不会修改或删除现有数据
"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.leasing import Contract
from app.models import Listing, Appointment, Favorite, Review, Payment, Notification
from app.models.community import Post, Comment
from app.models.config import SystemConfig
from sqlalchemy import text

def safe_migrate():
    """执行安全的数据库迁移 - 只添加缺失的字段"""
    app = create_app()
    
    with app.app_context():
        print("=" * 60)
        print("  [SAFE] 安全数据库迁移")
        print("=" * 60)
        print("\n[ ] 迁移内容:")
        print("  - users 表: 添加 gender 和 id_card 字段")
        print("  - contracts 表: 添加 public_id, landlord_signature, tenant_signature, signed_at 字段")
        print("\n[!] 重要: 不会删除或修改任何现有数据！")
        print("=" * 60)
        
        try:
            # 1. 先检查并添加 users 表字段
            print("\n[CHECK] 检查 users 表...")
            try:
                db.session.execute(text('SELECT gender FROM users LIMIT 1'))
                print("  [OK] gender 字段已存在")
            except Exception:
                print("  [ADD] 添加 gender 字段...")
                db.session.execute(text('ALTER TABLE users ADD COLUMN gender VARCHAR(10) NULL'))
                print("  [DONE] 完成")
            
            try:
                db.session.execute(text('SELECT id_card FROM users LIMIT 1'))
                print("  [OK] id_card 字段已存在")
            except Exception:
                print("  [ADD] 添加 id_card 字段...")
                db.session.execute(text('ALTER TABLE users ADD COLUMN id_card VARCHAR(20) NULL'))
                print("  [DONE] 完成")
            
            # 2. 检查并添加 contracts 表字段
            print("\n[CHECK] 检查 contracts 表...")
            try:
                db.session.execute(text('SELECT public_id FROM contracts LIMIT 1'))
                print("  [OK] public_id 字段已存在")
            except Exception:
                print("  [ADD] 添加 public_id 字段...")
                db.session.execute(text('ALTER TABLE contracts ADD COLUMN public_id VARCHAR(32) NULL'))
                print("  [DONE] 完成")
            
            try:
                db.session.execute(text('SELECT landlord_signature FROM contracts LIMIT 1'))
                print("  [OK] landlord_signature 字段已存在")
            except Exception:
                print("  [ADD] 添加 landlord_signature 字段...")
                db.session.execute(text('ALTER TABLE contracts ADD COLUMN landlord_signature VARCHAR(50) NULL'))
                print("  [DONE] 完成")
            
            try:
                db.session.execute(text('SELECT tenant_signature FROM contracts LIMIT 1'))
                print("  [OK] tenant_signature 字段已存在")
            except Exception:
                print("  [ADD] 添加 tenant_signature 字段...")
                db.session.execute(text('ALTER TABLE contracts ADD COLUMN tenant_signature VARCHAR(50) NULL'))
                print("  [DONE] 完成")
            
            try:
                db.session.execute(text('SELECT signed_at FROM contracts LIMIT 1'))
                print("  [OK] signed_at 字段已存在")
            except Exception:
                print("  [ADD] 添加 signed_at 字段...")
                db.session.execute(text('ALTER TABLE contracts ADD COLUMN signed_at DATETIME NULL'))
                print("  [DONE] 完成")
            
            db.session.commit()
            
            # 3. 为已有合同填充 public_id（如果有的话）
            print("\n[CHECK] 检查现有合同...")
            contracts = Contract.query.all()
            if contracts:
                print(f"  找到 {len(contracts)} 个现有合同")
                updated_count = 0
                for contract in contracts:
                    if not contract.public_id:
                        # 生成合同编号，类似 2029000001
                        count = Contract.query.filter(Contract.public_id.like('2029%')).count()
                        contract.public_id = f"2029{str(count + 1).zfill(6)}"
                        updated_count += 1
                
                if updated_count > 0:
                    db.session.commit()
                    print(f"  [DONE] 为 {updated_count} 个合同生成了编号")
            else:
                print("  暂无合同记录")
            
            print("\n" + "=" * 60)
            print("  [OK] 迁移成功完成！")
            print("  [STATS] 数据统计:")
            print(f"  - 用户总数: {User.query.count()}")
            print(f"  - 合同总数: {Contract.query.count()}")
            print("=" * 60)
            
        except Exception as e:
            db.session.rollback()
            print(f"\n[ERROR] 迁移过程中出现错误: {e}")
            print("\n[TIP] 提示: 如果字段已存在，可以忽略错误")
            print("      数据完全安全，没有被修改")

if __name__ == '__main__':
    safe_migrate()
