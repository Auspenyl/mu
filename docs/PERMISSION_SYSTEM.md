# 权限管理系统使用指南

## 📚 概述

项目已添加完整的权限管理系统，支持四种用户角色和细粒度的权限控制。

---

## 🔐 权限装饰器系统

所有权限装饰器定义在 `app/authorizations.py` 中。

### 基础装饰器

#### 1. `@require_login()` - 要求已登录
仅要求用户已登录，不限制角色。

```python
from app.authorizations import require_login

@app.route('/api/my-profile')
@require_login()
def get_profile():
    return f"欢迎 {current_user.username}"
```

**响应（未登录）：**
```json
{
  "error": "您需要登录才能进行此操作"
}
```

#### 2. `@require_role('landlord', 'admin')` - 要求特定角色
检查用户是否具有指定的角色。

```python
from app.authorizations import require_role

@app.route('/api/listings', methods=['POST'])
@require_role('landlord', 'admin')
def create_listing():
    return "房源创建成功"
```

**响应（租客尝试）：**
```json
{
  "error": "您需要使用 房东 或 管理员 账户登录"
}
```

### 便捷装饰器

```python
from app.authorizations import (
    require_tenant,           # 仅租客
    require_landlord,         # 仅房东
    require_landlord_or_admin,# 房东或管理员
    require_admin             # 仅管理员
)

@app.route('/api/pay-rent', methods=['POST'])
@require_tenant()
def pay_rent():
    return "租金支付成功"
```

### 所有者检查装饰器

#### `@require_listing_owner()` - 房源所有者检查
用于 `/listings/<id>` 类型的路由。

```python
from app.authorizations import require_listing_owner

@app.route('/listings/<int:listing_id>', methods=['PUT'])
@require_listing_owner()
def edit_listing(listing_id):
    return "房源编辑成功"
```

#### `@require_review_owner()` - 评论所有者检查
```python
from app.authorizations import require_review_owner

@app.route('/reviews/<int:review_id>', methods=['DELETE'])
@require_review_owner()
def delete_review(review_id):
    return "评论删除成功"
```

#### `@require_comment_owner()` - 帖子评论所有者检查
```python
from app.authorizations import require_comment_owner

@app.route('/comment/<int:comment_id>', methods=['DELETE'])
@require_comment_owner()
def delete_comment(comment_id):
    return "评论删除成功"
```

#### `@require_post_owner()` - 帖子所有者检查
```python
from app.authorizations import require_post_owner

@app.route('/post/<int:post_id>', methods=['DELETE'])
@require_post_owner()
def delete_post(post_id):
    return "帖子删除成功"
```

---

## 🔄 权限改进的功能

### 1. 房源发布（Listings）

**接口：** `POST /api/listings`

**改变：** 添加 `@require_landlord_or_admin()` 装饰器

**行为：**
- ✅ 房东可以发布房源
- ✅ 管理员可以代理发布房源
- ❌ 租客访问 → 403 Forbidden，提示"您需要使用 房东 或 管理员 账户登录"
- ❌ 未登录访问 → 401 Unauthorized

**示例请求：**
```bash
# 租客尝试发布
curl -X POST http://localhost:5000/api/listings \
  -H "Authorization: Bearer tenant_token" \
  -d '{"title":"房源1"}'

# 响应
{
  "error": "您需要使用 房东 或 管理员 账户登录"
}
```

### 2. 房源评论与回复

#### 添加评论
**接口：** `POST /api/listings/<id>/reviews`
**权限：** `@require_login()`
- 任何已登录用户都可以评价房源

#### 房东回复评论
**接口：** `POST /api/listings/<id>/reviews/<review_id>/reply`
**权限：** 房东权限检查
**新功能：** 房东可以直接在评论下回复

**请求示例：**
```json
{
  "comment": "感谢您的评价，欢迎再次光临！"
}
```

**数据库支持：**
- `reviews.parent_review_id` - 父评论ID
- `reviews.is_landlord_reply` - 标记是否为房东回复

#### 获取评论回复
**接口：** `GET /api/listings/<id>/reviews/<review_id>/replies`
**权限：** 无限制
**功能：** 获取评论下的所有回复

#### 删除评论
**接口：** `DELETE /api/reviews/<review_id>`
**权限：** 评论作者或管理员
**功能：** 删除自己的评论

### 3. 社区论坛评论回复

#### 添加顶级评论
**接口：** `POST /api/community/post/<post_id>/comment`
**权限：** `@login_required`
**功能：** 用户可以评论帖子

#### 回复评论（新功能）
**接口：** `POST /api/community/post/<post_id>/comment/<comment_id>/reply`
**权限：** `@login_required`
**新功能：** 支持二级评论（评论回复）

**请求示例：**
```json
{
  "content": "同意楼上的观点"
}
```

**数据库支持：**
- `comments.parent_comment_id` - 父评论ID

#### 获取评论回复
**接口：** `GET /api/community/post/<post_id>/comment/<comment_id>/replies`
**权限：** 无限制
**功能：** 获取评论下的所有回复

#### 删除评论
**接口：** `DELETE /api/comment/<comment_id>`
**权限：** 评论作者或管理员
**功能：** 删除自己或他人的评论

#### 删除帖子
**接口：** `DELETE /api/post/<post_id>`
**权限：** 帖子作者或管理员
**功能：** 删除自己或他人的帖子

---

## 📊 权限检查流程图

```
未登录用户
   ├─ 浏览房源列表 ✅
   ├─ 查看房源详情 ✅
   ├─ 查看评论 ✅
   ├─ 发布评论 ❌ → 提示登录
   ├─ 发布房源 ❌ → 提示"需要房东/管理员账户"
   ├─ 预约看房 ❌ → 提示登录
   └─ 社区论坛操作 ❌ → 提示登录

已登录租客
   ├─ 发布房源 ❌ → 403 Forbidden
   ├─ 评价房源 ✅
   ├─ 预约看房 ✅
   ├─ 支付租金 ✅（仅自己的）
   ├─ 社区发帖 ✅
   └─ 删除他人评论 ❌

已登录房东
   ├─ 发布房源 ✅
   ├─ 编辑自己的房源 ✅
   ├─ 回复评论 ✅（仅自己房源的）
   ├─ 查看预约 ✅（自己房源的）
   ├─ 确认/取消预约 ✅
   └─ 创建合同 ✅

管理员
   └─ 拥有所有权限 ✅
```

---

## 🗃️ 数据库迁移

已创建迁移文件：`migrations/versions/expand_reviews_comments_add_reply_support.py`

### 新增的数据库字段

**review 表扩展：**
```sql
ALTER TABLE reviews ADD COLUMN parent_review_id INT;
ALTER TABLE reviews ADD COLUMN is_landlord_reply BOOLEAN DEFAULT FALSE;
ALTER TABLE reviews ADD FOREIGN KEY (parent_review_id) REFERENCES reviews(id);
```

**comments 表扩展：**
```sql
ALTER TABLE comments ADD COLUMN parent_comment_id INT;
ALTER TABLE comments ADD FOREIGN KEY (parent_comment_id) REFERENCES comments(id);
```

### 执行迁移

```bash
# 在项目目录运行
python -m flask db upgrade
```

---

## 🔑 常见用法示例

### 示例 1：保护创建房源的接口

**之前（无权限检查）：**
```python
@listings.route('/listings', methods=['POST'])
def create_listing():
    # 任何人都可以创建（不安全）
    pass
```

**之后（添加权限检查）：**
```python
from app.authorizations import require_landlord_or_admin

@listings.route('/listings', methods=['POST'])
@require_landlord_or_admin()
def create_listing():
    # 仅房东和管理员可以创建
    pass
```

### 示例 2：实现评论删除功能

```python
from app.authorizations import require_comment_owner

@community_bp.route('/comment/<int:comment_id>', methods=['DELETE'])
@require_comment_owner()
def delete_comment(comment_id):
    """删除评论 - require_comment_owner 自动检查权限"""
    comment = Comment.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()
    
    return jsonify({'message': '评论删除成功'}), 200
```

### 示例 3：自定义角色检查

```python
from app.authorizations import require_role

@app.route('/admin-panel')
@require_role('admin')  # 仅管理员
def admin_panel():
    return "管理员面板"

@app.route('/landlord-tools')
@require_role('landlord', 'admin')  # 房东或管理员
def landlord_tools():
    return "房东工具"
```

---

## ⚠️ 注意事项

1. **装饰器顺序**：权限装饰器应该在 `@login_required` 之后或替代它
2. **错误处理**：所有装饰器都会自动返回 JSON 格式的错误消息
3. **管理员特权**：管理员角色拥有所有权限，自动绕过大多数权限检查
4. **自我操作**：用户只能编辑/删除自己的内容，除非是管理员

---

## 📝 后续改进建议

1. **角色扩展**：可以添加更多细分角色（如版主、审核员等）
2. **权限缓存**：对频繁检查的权限进行缓存
3. **审计日志**：记录所有权限检查和关键操作
4. **前端提示**：根据用户角色显示不同的菜单选项
5. **API 文档**：生成完整的 OpenAPI/Swagger 文档，标记权限要求

---

## 🔗 相关文件

- 权限装饰器：`app/authorizations.py`
- 模型定义：`app/models/user.py`、`app/models/leasing.py`、`app/models/community.py`
- 路由文件：
  - `app/listings/routes.py` - 房源管理（已更新）
  - `app/community/routes.py` - 社区论坛（已更新）
  - `app/appointments/routes.py` - 预约管理
  - `app/contracts/routes.py` - 合同管理
  - `app/payments/routes.py` - 支付管理
- 数据库迁移：`migrations/versions/expand_reviews_comments_add_reply_support.py`

