#!/usr/bin/env python3
"""
数据库迁移脚本 - 创建合同终止历史表
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from app import create_app
from app.extensions import db

def migrate_termination_history():
    """创建合同终止历史表"""
    app = create_app()
    
    with app.app_context():
        print("=" * 60)
        print("  创建合同终止历史表")
        print("=" * 60)
        
        try:
            # 创建表
            db.create_all()
            print("\n[OK] 表创建成功！")
            
            # 迁移现有数据到历史表（如果有）
            from app.models import Contract, ContractTerminationHistory
            contracts = Contract.query.filter(
                Contract.termination_requester_id.isnot(None)
            ).all()
            
            migrated_count = 0
            for contract in contracts:
                # 检查是否已经有历史记录
                existing = ContractTerminationHistory.query.filter_by(
                    contract_id=contract.id,
                    requester_id=contract.termination_requester_id,
                    request_reason=contract.termination_reason,
                    requested_at=contract.termination_request_at
                ).first()
                
                if not existing:
                    history = ContractTerminationHistory(
                        contract_id=contract.id,
                        requester_id=contract.termination_requester_id,
                        request_reason=contract.termination_reason,
                        requested_at=contract.termination_request_at,
                        admin_id=contract.termination_admin_id,
                        admin_reason=contract.termination_admin_reason,
                        processed_at=contract.termination_processed_at,
                        action='approve' if contract.status == 'terminated' else None
                    )
                    db.session.add(history)
                    migrated_count += 1
            
            if migrated_count > 0:
                db.session.commit()
                print(f"\n[OK] 迁移了 {migrated_count} 条历史记录！")
            else:
                print("\n[OK] 没有需要迁移的现有数据")
            
            print("\n" + "=" * 60)
            print("  迁移完成！")
            print("=" * 60)
            
        except Exception as e:
            print(f"\n[ERROR] 迁移失败: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    migrate_termination_history()
