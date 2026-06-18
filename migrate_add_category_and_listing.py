#!/usr/bin/env python3
"""
数据库迁移脚本：
1. 添加 MaintenanceRequest 的 category 字段
2. 添加 Complaint 的 listing_id 字段
"""
import pymysql
from sqlalchemy import text
from app.extensions import db
from app import create_app

def migrate():
    app = create_app()
    with app.app_context():
        try:
            # 1. 检查并添加 maintenance_requests 的 category 字段
            with db.engine.connect() as conn:
                result = conn.execute(
                    text("SHOW COLUMNS FROM maintenance_requests LIKE 'category'")
                )
                column_exists = result.fetchone() is not None
                
                if not column_exists:
                    conn.execute(
                        text("ALTER TABLE maintenance_requests ADD COLUMN category VARCHAR(50) NULL AFTER listing_id")
                    )
                    conn.commit()
                    print("✅ 成功添加 category 字段到 maintenance_requests 表")
                else:
                    print("ℹ️  maintenance_requests.category 已存在")
                
            # 2. 检查并添加 complaints 的 listing_id 字段
            with db.engine.connect() as conn:
                result = conn.execute(
                    text("SHOW COLUMNS FROM complaints LIKE 'listing_id'")
                )
                column_exists = result.fetchone() is not None
                
                if not column_exists:
                    conn.execute(
                        text("ALTER TABLE complaints ADD COLUMN listing_id INT NULL AFTER tenant_id")
                    )
                    try:
                        conn.execute(
                            text("ALTER TABLE complaints ADD INDEX idx_complaints_listing_id (listing_id)")
                        )
                    except:
                        pass  # 索引可能已存在
                    try:
                        conn.execute(
                            text("ALTER TABLE complaints ADD FOREIGN KEY (listing_id) REFERENCES listings(id)")
                        )
                    except:
                        pass  # 外键可能已存在
                    conn.commit()
                    print("✅ 成功添加 listing_id 字段到 complaints 表")
                else:
                    print("ℹ️  complaints.listing_id 已存在")
                
        except Exception as e:
            print(f"❌ 迁移失败: {e}")
            raise

if __name__ == "__main__":
    migrate()
