#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单版本：给当前登录用户创建测试数据
"""
from app import create_app
from app.extensions import db
from app.models import User
from app.models.leasing import MaintenanceRequest, Complaint, Listing

app = create_app()

with app.app_context():
    print("Creating test data...")
    
    # Find tenant2
    tenant = User.query.filter_by(username='tenant2').first()
    if not tenant:
        tenant = User.query.filter_by(role='tenant').first()
        print("Using tenant:", tenant.username)
    else:
        print("Found tenant2")
    
    # Find a listing
    listing = Listing.query.first()
    print("Using listing:", listing.title)
    
    # Create maintenance requests
    print("Creating maintenance requests...")
    req1 = MaintenanceRequest(
        tenant_id=tenant.id,
        listing_id=listing.id,
        category='水电维修',
        description='卫生间水龙头漏水',
        status='pending'
    )
    db.session.add(req1)
    
    req2 = MaintenanceRequest(
        tenant_id=tenant.id,
        listing_id=listing.id,
        category='家电故障',
        description='洗衣机不工作',
        status='in_progress'
    )
    db.session.add(req2)
    
    # Create complaints
    print("Creating complaints...")
    comp1 = Complaint(
        tenant_id=tenant.id,
        listing_id=listing.id,
        complaint_type='landlord',
        description='报修很慢',
        status='pending'
    )
    db.session.add(comp1)
    
    db.session.commit()
    
    print("Done! Now refresh the page.")
