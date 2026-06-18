#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查数据库中的报修和投诉数据
"""
import sys
from app import create_app
from app.extensions import db
from app.models.leasing import MaintenanceRequest, Complaint


def check_data():
    app = create_app()
    
    with app.app_context():
        print("="*50)
        print("检查数据库中的报修和投诉数据")
        print("="*50)
        
        # 检查报修记录
        print("\n【报修记录】")
        reqs = MaintenanceRequest.query.all()
        if reqs:
            print(f"共 {len(reqs)} 条报修记录：")
            for r in reqs:
                print(f"  ID: {r.id}")
                print(f"    租客ID: {r.tenant_id}")
                print(f"    房源ID: {r.listing_id}")
                print(f"    类别: {r.category}")
                print(f"    描述: {r.description[:50]}...")
                print(f"    状态: {r.status}")
                print(f"    创建时间: {r.created_at}")
                print("  ---")
        else:
            print("  暂无报修记录！")
        
        # 检查投诉记录
        print("\n【投诉记录】")
        comps = Complaint.query.all()
        if comps:
            print(f"共 {len(comps)} 条投诉记录：")
            for c in comps:
                print(f"  ID: {c.id}")
                print(f"    租客ID: {c.tenant_id}")
                print(f"    房源ID: {c.listing_id}")
                print(f"    类型: {c.complaint_type}")
                print(f"    描述: {c.description[:50]}...")
                print(f"    状态: {c.status}")
                print(f"    创建时间: {c.created_at}")
                print("  ---")
        else:
            print("  暂无投诉记录！")
        
        print("\n" + "="*50)
        print("检查完成！")
        print("="*50)


if __name__ == "__main__":
    check_data()
