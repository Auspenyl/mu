#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查看所有用户
"""
from app import create_app
from app.extensions import db
from app.models import User

app = create_app()

with app.app_context():
    print("All users:")
    users = User.query.all()
    for u in users:
        print(f"  ID: {u.id}, Username: {u.username}, Role: {u.role}")
