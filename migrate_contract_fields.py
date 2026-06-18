#!/usr/bin/env python3
"""
数据库迁移脚本 - 为合同系统添加新字段
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.leasing import Contract
from sqlalchemy import text

def migrate_database():
    """执行数据库迁移"""
    app = create_app()
    
    with app.app_context():
        print("开始数据库迁移...")
        
        # 1. 为 users 表添加 gender 和 id_card 字段
        try:
            with db.engine.connect() as conn:
                # 检查字段是否已存在
                result = conn.execute(text("PRAGMA table_info(users)"))
                columns = [row[1] for row in result.fetchall()]
                
                if 'gender' not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN gender VARCHAR(10)"))
                    print("✓ 已添加 users.gender 字段")
                
                if 'id_card' not in columns:
                    conn.execute(text("ALTER TABLE users ADD COLUMN id_card VARCHAR(20)"))
                    print("✓ 已添加 users.id_card 字段")
                
                conn.commit()
        except Exception as e:
            # 如果不是 SQLite，尝试 MySQL 方式
            try:
                with db.engine.connect() as conn:
                    # 先检查字段是否存在
                    try:
                        conn.execute(text("SELECT gender FROM users LIMIT 1"))
                        print("- users.gender 字段已存在")
                    except:
                        conn.execute(text("ALTER TABLE users ADD COLUMN gender VARCHAR(10)"))
                        print("✓ 已添加 users.gender 字段")
                    
                    try:
                        conn.execute(text("SELECT id_card FROM users LIMIT 1"))
                        print("- users.id_card 字段已存在")
                    except:
                        conn.execute(text("ALTER TABLE users ADD COLUMN id_card VARCHAR(20)"))
                        print("✓ 已添加 users.id_card 字段")
                    
                    conn.commit()
            except Exception as e2:
                print(f"警告：users 表字段添加可能已存在: {e2}")
        
        # 2. 为 contracts 表添加新字段
        try:
            with db.engine.connect() as conn:
                # 检查字段是否已存在
                result = conn.execute(text("PRAGMA table_info(contracts)"))
                columns = [row[1] for row in result.fetchall()]
                
                if 'public_id' not in columns:
                    conn.execute(text("ALTER TABLE contracts ADD COLUMN public_id VARCHAR(32)"))
                    print("✓ 已添加 contracts.public_id 字段")
                
                if 'landlord_signature' not in columns:
                    conn.execute(text("ALTER TABLE contracts ADD COLUMN landlord_signature VARCHAR(50)"))
                    print("✓ 已添加 contracts.landlord_signature 字段")
                
                if 'tenant_signature' not in columns:
                    conn.execute(text("ALTER TABLE contracts ADD COLUMN tenant_signature VARCHAR(50)"))
                    print("✓ 已添加 contracts.tenant_signature 字段")
                
                if 'signed_at' not in columns:
                    conn.execute(text("ALTER TABLE contracts ADD COLUMN signed_at DATETIME"))
                    print("✓ 已添加 contracts.signed_at 字段")
                
                conn.commit()
        except Exception as e:
            # 如果不是 SQLite，尝试 MySQL 方式
            try:
                with db.engine.connect() as conn:
                    # 尝试逐个添加字段，忽略已存在的错误
                    fields = [
                        ('public_id', 'VARCHAR(32)'),
                        ('landlord_signature', 'VARCHAR(50)'),
                        ('tenant_signature', 'VARCHAR(50)'),
                        ('signed_at', 'DATETIME')
                    ]
                    
                    for field_name, field_type in fields:
                        try:
                            conn.execute(text(f"SELECT {field_name} FROM contracts LIMIT 1"))
                            print(f"- contracts.{field_name} 字段已存在")
                        except:
                            conn.execute(text(f"ALTER TABLE contracts ADD COLUMN {field_name} {field_type}"))
                            print(f"✓ 已添加 contracts.{field_name} 字段")
                    
                    conn.commit()
            except Exception as e2:
                print(f"警告：contracts 表字段添加可能已存在: {e2}")
        
        print("\n迁移完成！")

if __name__ == '__main__':
    migrate_database()
