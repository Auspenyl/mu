#!/usr/bin/env python3
"""
数据库迁移脚本 - 为合同终止功能添加缺失字段
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from app import create_app
from app.extensions import db
from sqlalchemy import text

def migrate_contract_termination_fields():
    """添加合同终止相关字段到数据库"""
    app = create_app()
    
    with app.app_context():
        print("=" * 60)
        print("  合同终止功能字段迁移")
        print("=" * 60)
        
        # 要添加的字段列表
        termination_fields = [
            ('termination_requester_id', 'INT(11) NULL'),
            ('termination_reason', 'TEXT NULL'),
            ('termination_request_at', 'DATETIME NULL'),
            ('termination_admin_id', 'INT(11) NULL'),
            ('termination_admin_reason', 'TEXT NULL'),
            ('termination_processed_at', 'DATETIME NULL'),
            ('original_status', 'VARCHAR(20) NULL')
        ]
        
        try:
            with db.engine.connect() as conn:
                print("\n正在检查 contracts 表...")
                
                for field_name, field_type in termination_fields:
                    try:
                        # 先尝试查询字段是否已存在
                        conn.execute(text(f"SELECT {field_name} FROM contracts LIMIT 1"))
                        print(f"  [OK] {field_name} 字段已存在")
                    except Exception:
                        # 字段不存在，添加它
                        print(f"  [ADD] 添加 {field_name} 字段...")
                        conn.execute(text(f"ALTER TABLE contracts ADD COLUMN {field_name} {field_type}"))
                        print(f"  [DONE] {field_name} 添加完成")
                
                conn.commit()
                print("\n" + "=" * 60)
                print("  [SUCCESS] 所有字段迁移成功！")
                print("=" * 60)
                
        except Exception as e:
            print(f"\n[ERROR] 迁移过程中出现错误: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    migrate_contract_termination_fields()
