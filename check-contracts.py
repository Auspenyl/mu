#!/usr/bin/env python3
from app import create_app
from app.extensions import db
from app.models.leasing import Contract, Listing

app = create_app()
with app.app_context():
    print("=== 检查 tenant2 (ID5) 的合同 ===")
    contracts = Contract.query.filter_by(tenant_id=5).all()
    print(f"找到 {len(contracts)} 条合同")
    for c in contracts:
        print(f"  合同ID: {c.id}, 房源ID: {c.listing_id}, 状态: {c.status}, tenant_id: {c.tenant_id}")
