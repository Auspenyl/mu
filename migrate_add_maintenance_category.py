#!/usr/bin/env python3
"""
添加 MaintenanceRequest 的 category 字段的数据库迁移脚本
"""
import pymysql
from app.extensions import db
from app import create_app

def migrate():
    app = create_app()
    with app.app_context():
        # 直接执行 SQL 添加列
        try:
            # 检查列是否已存在
            result = db.engine.execute(
                "SHOW COLUMNS FROM maintenance_requests LIKE 'category'"
            )
            column_exists = result.fetchone() is not None
            
            if not column_exists:
                db.engine.execute(
                    "ALTER TABLE maintenance_requests ADD COLUMN category VARCHAR(50) NULL AFTER listing_id"
                )
                print("✅ 成功添加 category 字段到 maintenance_requests 表")
            else:
                print("ℹ️  category 字段已存在，无需迁移")
                
        except Exception as e:
            print(f"❌ 迁移失败: {e}")
            raise

if __name__ == "__main__":
    migrate()
