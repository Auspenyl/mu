#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建测试报修和投诉数据
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from app import create_app
from app.extensions import db
from app.models import User
from app.models.leasing import MaintenanceRequest, Complaint, Listing, MaintenanceHistory, ComplaintHistory
from datetime import datetime

def create_test_data():
    app = create_app()
    
    with app.app_context():
        try:
            # 查找第一个租客
            tenant = User.query.filter_by(role='tenant').first()
            if not tenant:
                print("[WARNING] No tenant user found!")
                return False
            
            print(f"[OK] Using tenant: {tenant.username} (ID: {tenant.id})")
            
            # 查找第一个房东
            landlord = User.query.filter_by(role='landlord').first()
            if not landlord:
                print("[WARNING] No landlord user found!")
                return False
            
            print(f"[OK] Using landlord: {landlord.username} (ID: {landlord.id})")
            
            # 查找第一个房源
            listing = Listing.query.filter_by(landlord_id=landlord.id).first()
            if not listing:
                print("[WARNING] No listing found!")
                return False
            
            print(f"[OK] Using listing: {listing.title} (ID: {listing.id})")
            
            # 创建测试报修
            print("\n--- Creating test maintenance requests ---")
            
            # 报修1
            req1 = MaintenanceRequest(
                tenant_id=tenant.id,
                listing_id=listing.id,
                category='水电维修',
                description='浴室水龙头漏水，需要维修',
                status='pending'
            )
            db.session.add(req1)
            db.session.flush()
            
            hist1 = MaintenanceHistory(
                maintenance_id=req1.id,
                user_id=tenant.id,
                action='created',
                note='提交报修申请'
            )
            db.session.add(hist1)
            print(f"[OK] Created maintenance 1: {req1.description[:30]}...")
            
            # 报修2
            req2 = MaintenanceRequest(
                tenant_id=tenant.id,
                listing_id=listing.id,
                category='家电故障',
                description='冰箱不制冷了',
                status='in_progress'
            )
            db.session.add(req2)
            db.session.flush()
            
            hist2 = MaintenanceHistory(
                maintenance_id=req2.id,
                user_id=tenant.id,
                action='created',
                note='提交报修申请'
            )
            db.session.add(hist2)
            print(f"[OK] Created maintenance 2: {req2.description[:30]}...")
            
            # 报修3
            req3 = MaintenanceRequest(
                tenant_id=tenant.id,
                listing_id=listing.id,
                category='其他问题',
                description='门铃坏了',
                status='completed'
            )
            db.session.add(req3)
            db.session.flush()
            
            hist3 = MaintenanceHistory(
                maintenance_id=req3.id,
                user_id=tenant.id,
                action='created',
                note='提交报修申请'
            )
            db.session.add(hist3)
            print(f"[OK] Created maintenance 3: {req3.description[:30]}...")
            
            # 创建测试投诉
            print("\n--- Creating test complaints ---")
            
            # 投诉1
            comp1 = Complaint(
                tenant_id=tenant.id,
                listing_id=listing.id,
                complaint_type='landlord',
                description='房东反应太慢，报修很久了都不处理',
                status='pending'
            )
            db.session.add(comp1)
            db.session.flush()
            
            chist1 = ComplaintHistory(
                complaint_id=comp1.id,
                user_id=tenant.id,
                action='created',
                note='提交投诉'
            )
            db.session.add(chist1)
            print(f"[OK] Created complaint 1: {comp1.description[:30]}...")
            
            db.session.commit()
            print("\n[SUCCESS] Test data created!")
            print(f"  - Maintenance: 3")
            print(f"  - Complaints: 1")
            
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"\n[ERROR] Failed to create test data: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    success = create_test_data()
    sys.exit(0 if success else 1)
