# 权限系统实现总结

## ✅ 完成的改进

### 1. **新创建的文件**

#### `app/authorizations.py` - 权限装饰器系统
提供了统一的权限检查装饰器，包括：
- `@require_login()` - 要求已登录
- `@require_role()` - 要求特定角色
- `@require_tenant()` - 仅租客
- `@require_landlord()` - 仅房东
- `@require_landlord_or_admin()` - 房东或管理员
- `@require_admin()` - 仅管理员
- `@require_listing_owner()` - 房源所有者
- `@require_review_owner()` - 评论作者
- `@require_comment_owner()` - 评论作者
- `@require_post_owner()` - 帖子作者

---

### 2. **模型扩展**

#### `app/models/leasing.py` - Review 模型
**新增字段：**
```python
parent_review_id = db.Column(db.Integer, db.ForeignKey('reviews.id'), nullable=True)
is_landlord_reply = db.Column(db.Boolean, default=False)
```

**新增关系：**
```python
replies = db.relationship('Review', remote_side=[id], backref='parent_review', lazy=True, cascade="all, delete-orphan")
```

**功能：** 支持评论回复（二级评论），区分房东回复

#### `app/models/community.py` - Comment 模型
**新增字段：**
```python
parent_comment_id = db.Column(db.Integer, db.ForeignKey('comments.id'), nullable=True)
```

**新增关系：**
```python
replies = db.relationship('Comment', remote_side=[id], backref='parent_comment', lazy=True, cascade="all, delete-orphan")
```

**功能：** 支持论坛评论回复

---

### 3. **数据库迁移**

#### 新文件：`migrations/versions/expand_reviews_comments_add_reply_support.py`

**升级脚本：**
- 为 `reviews` 表添加 `parent_review_id` 和 `is_landlord_reply` 字段
- 为 `comments` 表添加 `parent_comment_id` 字段
- 添加自外键关系支持回复功能

**降级脚本：** 删除上述字段和外键

---

### 4. **房源管理路由改进** (`app/listings/routes.py`)

#### 权限保护
- `POST /api/listings` - **添加** `@require_landlord_or_admin()` 装饰器
  - 未登录用户：401 Unauthorized
  - 租客：403 Forbidden，提示"需要房东或管理员账户"

#### 新增评论回复功能

**POST `/api/listings/<int:listing_id>/reviews/<int:review_id>/reply`**
- 房东可以直接回复自己房源的评论
- 自动标记 `is_landlord_reply=True`
- 示例请求：
  ```json
  {"comment": "感谢您的评价"}
  ```

**GET `/api/listings/<int:listing_id>/reviews/<int:review_id>/replies`**
- 获取评论的所有回复
- 无权限限制（公开信息）

**DELETE `/api/reviews/<int:review_id>`**
- 评论作者或管理员可以删除评论
- 自动进行权限检查

---

### 5. **社区论坛路由改进** (`app/community/routes.py`)

#### 权限保护
- `POST /community/post/create` - 保持 `@login_required`（任何已登录用户）
- `POST /community/post/<int:post_id>/comment` - 保持 `@login_required`

#### 新增功能

**文件导入优化：**
```python
from app.authorizations import require_login, require_post_owner, require_comment_owner
```

**POST `/community/post/<int:post_id>/comment/<int:comment_id>/reply`**
- 已登录用户可以回复评论
- 支持 JSON 和表单两种请求方式
- 示例内容：
  ```json
  {"content": "同意楼上观点"}
  ```

**GET `/community/post/<int:post_id>/comment/<int:comment_id>/replies`**
- 获取评论的所有回复
- 返回 JSON 格式数据

**DELETE `/community/comment/<int:comment_id>`**
- 评论作者或管理员可以删除
- 支持 DELETE 和 POST 方法（兼容前端）

**DELETE `/community/post/<int:post_id>`**
- 帖子作者或管理员可以删除
- 支持 DELETE 和 POST 方法（兼容前端）

---

## 🔄 权限检查流程

### 完整的权限层次

```
系统角色：
├─ 未登录用户 (anonymous)
│  ├─ 可读：房源列表、房源详情、评论、社区帖子
│  └─ 可写：❌ （需要登录）
│
├─ 租客 (tenant)
│  ├─ 可读：所有内容 + 自己的预约/合同
│  ├─ 可写：
│  │  ├─ 评价房源 ✅
│  │  ├─ 预约看房 ✅
│  │  ├─ 支付租金 ✅
│  │  ├─ 社区发帖 ✅
│  │  ├─ 社区评论 ✅
│  │  └─ 发布房源 ❌
│  └─ 可删：自己的评论/帖子
│
├─ 房东 (landlord)
│  ├─ 可读：所有内容 + 自己房源的信息
│  ├─ 可写：
│  │  ├─ 发布房源 ✅
│  │  ├─ 编辑自己的房源 ✅
│  │  ├─ 回复房源评论 ✅
│  │  ├─ 创建合同 ✅
│  │  ├─ 社区发帖 ✅
│  │  └─ 社区评论 ✅
│  └─ 可删：自己的房源/评论/帖子
│
└─ 管理员 (admin)
   ├─ 可读：所有内容
   ├─ 可写：所有操作 ✅
   └─ 可删：所有内容
```

---

## 📋 API 端点变更清单

| 端点 | 方法 | 权限 | 状态 | 备注 |
|------|------|------|------|------|
| `/api/listings` | POST | landlord/admin | ✅ 已添加 | 添加权限检查 |
| `/api/listings/<id>/reviews` | POST | login_required | ✅ 已有 | 任何登录用户 |
| `/api/listings/<id>/reviews/<id>/reply` | POST | landlord | 🆕 新增 | 房东可回复 |
| `/api/listings/<id>/reviews/<id>/replies` | GET | 无限制 | 🆕 新增 | 获取回复 |
| `/api/reviews/<id>` | DELETE | owner/admin | 🆕 新增 | 删除评论 |
| `/community/post/create` | POST | login_required | ✅ 已有 | 已登录用户 |
| `/community/post/<id>/comment` | POST | login_required | ✅ 已有 | 已登录用户 |
| `/community/post/<id>/comment/<id>/reply` | POST | login_required | 🆕 新增 | 已登录用户 |
| `/community/post/<id>/comment/<id>/replies` | GET | 无限制 | 🆕 新增 | 获取回复 |
| `/community/comment/<id>` | DELETE | owner/admin | 🆕 新增 | 删除评论 |
| `/community/post/<id>` | DELETE | owner/admin | 🆕 新增 | 删除帖子 |

---

## 🧪 测试建议

### 1. 测试未登录用户购物流程

```bash
# 未登录：尝试发布房源
curl -X POST http://localhost:5000/api/listings \
  -H "Content-Type: application/json" \
  -d '{"title":"Test"}'

# 预期响应：401 Unauthorized
# {"error": "您需要登录才能进行此操作"}

# 未登录：查看房源列表（应该允许）
curl http://localhost:5000/api/listings?status=available

# 预期响应：200 OK，房源列表
```

### 2. 测试租客权限限制

```bash
# 租客登录并尝试发布房源
curl -X POST http://localhost:5000/api/listings \
  -H "Authorization: Bearer {tenant_token}" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test"}'

# 预期响应：403 Forbidden
# {"error": "您需要使用 房东 或 管理员 账户登录"}
```

### 3. 测试房东回复功能

```bash
# 房东登录并回复评论
curl -X POST http://localhost:5000/api/listings/1/reviews/1/reply \
  -H "Authorization: Bearer {landlord_token}" \
  -H "Content-Type: application/json" \
  -d '{"comment": "感谢您的评价！"}'

# 预期响应：201 Created
# {"message": "回复成功", "reply_id": 2}

# 获取该评论的所有回复
curl http://localhost:5000/api/listings/1/reviews/1/replies

# 预期响应：200 OK，包含所有回复
```

### 4. 测试评论删除权限

```bash
# 租客尝试删除别人的评论
curl -X DELETE http://localhost:5000/api/reviews/2 \
  -H "Authorization: Bearer {other_tenant_token}"

# 预期响应：403 Forbidden
# {"error": "您无权删除此评论"}

# 评论作者删除自己的评论
curl -X DELETE http://localhost:5000/api/reviews/2 \
  -H "Authorization: Bearer {comment_author_token}"

# 预期响应：200 OK
# {"message": "评论删除成功"}
```

---

## 📦 文件修改汇总

| 文件 | 类型 | 修改内容 |
|------|------|--------|
| `app/authorizations.py` | 🆕 新建 | 权限装饰器系统 |
| `app/models/leasing.py` | ✏️ 修改 | Review 模型扩展 |
| `app/models/community.py` | ✏️ 修改 | Comment 模型扩展 |
| `app/listings/routes.py` | ✏️ 修改 | 添加权限检查和回复功能 |
| `app/community/routes.py` | ✏️ 修改 | 添加权限检查和回复功能 |
| `migrations/versions/expand_reviews_comments_add_reply_support.py` | 🆕 新建 | 数据库迁移 |
| `docs/PERMISSION_SYSTEM.md` | 🆕 新建 | 权限系统文档 |

---

## 🚀 后续步骤

1. **执行迁移**
   ```bash
   cd c:\Users\pengc\Desktop\mu
   python -m flask db upgrade
   ```

2. **前端集成**
   - 未登录用户点击发布房源时显示：
     ```
     🔐 您需要使用房东或管理员账户登录才能发布房源
     [登录房东账户] [注册成为房东]
     ```
   - 在评论区添加回复按钮和输入框
   - 在删除操作前确认权限

3. **测试所有权限流程**
   - 使用不同角色用户进行测试
   - 验证错误消息是否清晰

4. **文档更新**
   - 更新 API 文档，标记权限要求
   - 更新前端集成指南

---

## 💡 常见问题解答

### Q: 如何添加新的权限检查？
A: 在 `app/authorizations.py` 中添加新的装饰器，然后在路由中使用。

### Q: 如何区分房东的回复和租客的评论？
A: 使用 `Review` 模型中的 `is_landlord_reply` 字段。房东回复时自动设置为 `True`。

### Q: 评论能删除吗？
A: 可以。新增了 `DELETE /api/reviews/<id>` 和 `DELETE /api/comment/<id>` 端点。

### Q: 未登录用户可以查看评论吗？
A: 可以。查看评论没有权限限制，只有发表、回复、删除需要登录。

---

## 🔗 相关文档
- [权限系统详细指南](PERMISSION_SYSTEM.md)
- [用户角色和权限矩阵](#权限检查流程)

