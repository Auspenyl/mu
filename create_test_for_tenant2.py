#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
给tenant2创建测试报修和投诉数据
"""
import sys
from app import create_app
from app.extensions import db
from app.models import User
from app.models.leasing import MaintenanceRequest, Complaint, Listing, Contract


def create_test_data():
    app = create_app()
    
    with app.app_context():
        print("="*50)
        print("给tenant2创建测试数据")
        print("="*50)
        
        # 1. 找到tenant2
        tenant = User.query.filter_by(username='tenant2').first()
        if not tenant:
            print("[ERROR] 找不到tenant2！")
            # 找其他租客试试
            tenant = User.query.filter_by(role='tenant').first()
            if not tenant:
                print("[ERROR] 找不到任何租客！")
                return False
            print(f"[WARNING] 使用租客：{tenant.username} (ID: {tenant.id})")
        else:
            print(f"[OK] 找到tenant2 (ID: {tenant.id})")
        
        # 2. 找一个房源
        listing = Listing.query.first()
        if not listing:
            print("[ERROR] 找不到房源！")
            return False
        print(f"[OK] 使用房源：{listing.title} (ID: {listing.id})")
        
        # 3. 删除这个用户旧的测试数据（避免重复）
        print("\n正在清理旧数据...")
        MaintenanceRequest.query.filter_by(tenant_id=tenant.id).delete()
        Complaint.query.filter_by(tenant_id=tenant.id).delete()
        db.session.commit()
        print("[OK] 清理完成")
        
        # 4. 创建测试报修
        print("\n正在创建报修记录...")
        
        req1 = MaintenanceRequest(
            tenant_id=tenant.id,
            listing_id=listing.id,
            category='水电维修',
            description='卫生间水龙头漏水，需要尽快维修',
            status='pending'
        )
        db.session.add(req1)
        
        req2 = MaintenanceRequest(
            tenant_id=tenant.id,
            listing_id=listing.id,
            category='家电故障',
            description='洗衣机不工作了，按电源键没反应',
            status='in_progress'
        )
        db.session.add(req2)
        
        req3 = MaintenanceRequest(
            tenant_id=tenant.id,
            listing_id=listing.id,
            category='其他问题',
            description='楼道灯坏了，晚上回家很不方便',
            status='completed'
        )
        db.session.add(req3)
        
        # 5. 创建测试投诉
        print("正在创建投诉记录...")
        
        comp1 = Complaint(
            tenant_id=tenant.id,
            listing_id=listing.id,
            complaint_type='landlord',
            description='报修已经三天了，房东还没有安排维修',
            status='pending'
        )
        db.session.add(comp1)
        
        comp2 = Complaint(
            tenant_id=tenant.id,
            listing_id=listing.id,
            complaint_type='property',
            description='小区卫生状况差，垃圾桶满了也没人清理',
            status='processing'
        )
        db.session.add(comp2)
        
        db.session.commit()
        
        print("\n" + "="*50)
        print("✅ 测试数据创建成功！")
        print(f"   用户：{tenant.username} (ID: {tenant.id})")
        print(f"   报修：3条")
        print(f"   投诉：2条")
        print("="*50)
        print("\n现在请刷新服务中心页面，就能看到数据了！")
        
        return True


if __name__ == "__main__":
    success = create_test_data()
    sys.exit(0 if success else 1)
