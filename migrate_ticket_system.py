#!/usr/bin/env python3
"""
数据库迁移脚本 - 工单系统
添加MaintenanceRequest.category字段
添加Complaint.listing_id字段
创建MaintenanceHistory和ComplaintHistory表
"""
import sys
from sqlalchemy import text
from app import create_app
from app.extensions import db

def migrate():
    app = create_app()
    
    with app.app_context():
        try:
            # 1. 检查并添加 maintenance_requests.category 字段
            print("检查 maintenance_requests 表...")
            with db.engine.connect() as conn:
                result = conn.execute(text("SHOW COLUMNS FROM maintenance_requests LIKE 'category'"))
                column_exists = result.fetchone() is not None
                
                if not column_exists:
                    print("添加 category 字段...")
                    conn.execute(text("ALTER TABLE maintenance_requests ADD COLUMN category VARCHAR(50) NULL AFTER listing_id"))
                    conn.commit()
                    print("✅ category 字段添加成功")
                else:
                    print("ℹ️ category 字段已存在")
            
            # 2. 检查并添加 complaints.listing_id 字段
            print("\n检查 complaints 表...")
            with db.engine.connect() as conn:
                result = conn.execute(text("SHOW COLUMNS FROM complaints LIKE 'listing_id'"))
                column_exists = result.fetchone() is not None
                
                if not column_exists:
                    print("添加 listing_id 字段...")
                    conn.execute(text("ALTER TABLE complaints ADD COLUMN listing_id INT NULL AFTER tenant_id"))
                    try:
                        conn.execute(text("ALTER TABLE complaints ADD INDEX idx_complaints_listing_id (listing_id)"))
                    except:
                        pass
                    conn.commit()
                    print("✅ listing_id 字段添加成功")
                else:
                    print("ℹ️ listing_id 字段已存在")
            
            # 3. 检查并创建 maintenance_history 表
            print("\n检查 maintenance_history 表...")
            with db.engine.connect() as conn:
                result = conn.execute(text("SHOW TABLES LIKE 'maintenance_history'"))
                table_exists = result.fetchone() is not None
                
                if not table_exists:
                    print("创建 maintenance_history 表...")
                    conn.execute(text("""
                        CREATE TABLE maintenance_history (
                            id INT AUTO_INCREMENT PRIMARY KEY,
                            maintenance_id INT NOT NULL,
                            user_id INT NOT NULL,
                            action VARCHAR(50) NOT NULL,
                            note TEXT NULL,
                            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                            FOREIGN KEY (maintenance_id) REFERENCES maintenance_requests(id) ON DELETE CASCADE,
                            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                            INDEX idx_mh_maintenance_id (maintenance_id),
                            INDEX idx_mh_user_id (user_id)
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    """))
                    conn.commit()
                    print("✅ maintenance_history 表创建成功")
                else:
                    print("ℹ️ maintenance_history 表已存在")
            
            # 4. 检查并创建 complaint_history 表
            print("\n检查 complaint_history 表...")
            with db.engine.connect() as conn:
                result = conn.execute(text("SHOW TABLES LIKE 'complaint_history'"))
                table_exists = result.fetchone() is not None
                
                if not table_exists:
                    print("创建 complaint_history 表...")
                    conn.execute(text("""
                        CREATE TABLE complaint_history (
                            id INT AUTO_INCREMENT PRIMARY KEY,
                            complaint_id INT NOT NULL,
                            user_id INT NOT NULL,
                            action VARCHAR(50) NOT NULL,
                            note TEXT NULL,
                            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                            FOREIGN KEY (complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,
                            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                            INDEX idx_ch_complaint_id (complaint_id),
                            INDEX idx_ch_user_id (user_id)
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                    """))
                    conn.commit()
                    print("✅ complaint_history 表创建成功")
                else:
                    print("ℹ️ complaint_history 表已存在")
            
            print("\n🎉 数据库迁移完成！")
            
        except Exception as e:
            print(f"\n❌ 迁移失败: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        return True

if __name__ == "__main__":
    success = migrate()
    sys.exit(0 if success else 1)
