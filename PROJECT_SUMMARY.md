# 乌托邦智能房屋租赁系统 - 项目完成情况

## 📋 项目概览

这是一个现代化的房屋租赁管理系统，采用 Flask + SQLAlchemy + MySQL 架构，支持房东和租客两端业务流程。

---

## ✅ 完成情况总结

### 1. 项目结构与架构
- ✅ 采用 Flask 蓝图模式，模块化设计
- ✅ 所有核心模块已建立并注册：
  - `auth` - 用户认证系统
  - `listings` - 房源管理
  - `search` - 搜索功能
  - `appointments` - 看房预约
  - `contracts` - 租赁合同
  - `payments` - 租金支付
  - `views` - 页面路由

### 2. 数据库与模型
- ✅ 数据模型已与数据库表结构对齐
- ✅ 已创建迁移：`b22b76f566c3_align_models_schema.py`
- ✅ 数据库包含以下表：
  - `users` - 用户信息（房东、租客、管理员）
  - `listings` - 房源信息及相关字段
  - `listing_images` - 房源图片/3D模型
  - `appointments` - 看房预约
  - `contracts` - 租赁合同
  - `payments` - 租金支付
  - `news` - 物业公告
  - `maintenance_requests` - 报修申请
  - `complaints` - 投诉举报

### 3. 后端接口（API）
已实现以下接口：

#### 用户认证 (`/api/auth`)
- `POST /register` - 用户注册
- `POST /login` - 用户登录
- `POST /logout` - 用户登出
- `GET /profile` - 获取个人信息
- `PUT /profile` - 更新个人信息
- `POST /change-password` - 修改密码

#### 房源管理 (`/api/listings`)
- `POST /listings` - 发布房源（支持图片上传）
- `GET /listings` - 获取房源列表（支持筛选）
- `GET /listings/<id>` - 获取房源详情
- `PUT /listings/<id>/status` - 更新房源状态
- `DELETE /listings/<id>` - 删除房源
- `GET /listings/<id>/detail` - 页面查看房源详情

#### 搜索 (`/api/search`)
- `GET /search` - 智能搜索房源（支持关键词、地区、户型、价格筛选）

#### 预约 (`/api/appointments`)
- `POST /` - 创建看房预约
- `GET /` - 获取预约列表
- `GET /<id>` - 获取预约详情
- `PUT /<id>/confirm` - 房东确认预约
- `PUT /<id>/cancel` - 取消预约

#### 合同 (`/api/contracts`)
- `POST /` - 创建租赁合同（自动生成租金账单）
- `GET /` - 获取合同列表
- `GET /<id>` - 获取合同详情
- `PUT /<id>/terminate` - 终止合同

#### 支付 (`/api/payments`)
- `GET /contract/<id>` - 获取合同的租金账单
- `GET /<id>` - 获取账单详情
- `PUT /<id>/pay` - 支付租金
- `PUT /<id>/overdue` - 标记逾期

### 4. 前端页面
已创建以下页面模板：

| 页面 | 路径 | 功能 |
|------|------|------|
| 首页 | `/` | 房源浏览和推荐 |
| 登录 | `/login` | 用户登录 |
| 注册 | `/register` | 用户注册 |
| 个人中心 | `/profile` | 个人信息管理和快捷操作 |
| 发布房源 | `/api/listings/create` | 房东发布房源 |
| 房源详情 | `/api/listings/<id>/detail` | 查看房源详情 |
| 预约管理 | `/appointments` | 房东/租客预约管理 |
| 合同管理 | `/contracts` | 房东/租客合同管理 |
| 租金账单 | `/payments` | 租客查看和支付租金 |

### 5. 数据存储规则
- **结构化数据**：所有业务数据存储在 `smart_rental` MySQL 数据库
- **文件数据**：图片、合同等文件存储在项目的 `uploads/` 目录
- **配置和秘钥**：在 `.env` 文件中管理环境变量

---

## 🚀 核心业务流程

### 房东端工作流
1. 注册账户（选择"房东"角色）
2. 发布房源（包括标题、描述、价格、地区、图片等）
3. 管理房源（上架/下架/删除）
4. 查看看房预约
5. 确认预约并创建合同
6. 管理租客、合同和租金

### 租客端工作流
1. 注册账户（选择"租客"角色）
2. 浏览/搜索房源
3. 提交看房预约
4. 等待房东确认
5. 签约（房东创建合同）
6. 查看和支付租金账单
7. 管理自己的合同和预约

---

## 📁 项目文件结构

```
mu/
├── app/
│   ├── auth/                 # 认证模块
│   ├── listings/             # 房源模块
│   ├── search/               # 搜索模块
│   ├── appointments/         # 预约模块
│   ├── contracts/            # 合同模块
│   ├── payments/             # 支付模块
│   ├── views/                # 页面路由模块
│   ├── models/               # 数据模型
│   ├── templates/            # HTML 模板
│   ├── static/               # 静态资源
│   ├── extensions.py         # Flask 扩展初始化
│   ├── __init__.py           # Flask 应用工厂
│   └── modules/              # 蓝图注册
├── migrations/               # 数据库迁移
├── uploads/                  # 文件上传目录
├── config.py                 # 配置文件
├── run.py                    # 应用启动脚本
├── requirements.txt          # 依赖列表
├── .env.example              # 环境变量示例
├── .vscode/                  # VS Code 配置
└── README.md                 # 本文档
```

---

## 🔧 环境配置

### Python 环境
- Python 3.14.4
- 虚拟环境位置：`venv/`
- 所有依赖已安装在虚拟环境中

### 数据库
- MySQL 服务器运行在 `127.0.0.1:3306`
- 数据库名称：`smart_rental`
- 需要正确配置 `.env` 中的 `DATABASE_URL`

### 环境变量 (.env)
复制 `.env.example` 为 `.env` 并填写以下内容：
```
FLASK_ENV=development
FLASK_APP=run.py
SECRET_KEY=your-secret-key-here
DATABASE_URL=mysql+pymysql://root:password@127.0.0.1:3306/smart_rental
```

---

## 🧪 测试和运行

### 启动应用
```bash
# 激活虚拟环境
.\venv\Scripts\activate

# 运行应用
python run.py
```

应用将在 `http://127.0.0.1:5000` 启动。

### 访问流程
1. 打开 `http://127.0.0.1:5000/` 查看首页
2. 点击"免费注册"或"登录"
3. 注册新账户（选择房东或租客）
4. 登录并完成相应操作

---

## 📝 后续开发计划

### 短期（优先级高）
- [ ] 改进用户界面和交互体验
- [ ] 添加租客编辑个人信息功能
- [ ] 实现真实的支付系统集成
- [ ] 添加房源评分和评论系统
- [ ] 完善搜索和筛选条件

### 中期
- [ ] 实现管理员后台系统
- [ ] 添加消息/通知系统
- [ ] 实现用户身份验证（实名认证）
- [ ] 添加合同电子签名
- [ ] 完善报修和投诉流程

### 长期
- [ ] 移动端 App（iOS/Android）
- [ ] 支付宝/微信支付集成
- [ ] 房源智能推荐系统
- [ ] 信用评分系统
- [ ] 法律纠纷仲裁系统

---

## ⚙️ 技术栈

- **后端框架**：Flask 3.0.0
- **数据库**：MySQL + SQLAlchemy ORM
- **用户认证**：Flask-Login
- **数据库迁移**：Flask-Migrate
- **缓存**：Flask-Caching
- **限流**：Flask-Limiter
- **邮件**：Flask-Mail
- **前端**：Bootstrap 5 + Vanilla JS

---

## 📞 联系与支持

如遇问题，请检查：
1. MySQL 是否运行且数据库已创建
2. `.env` 配置是否正确
3. Python 虚拟环境是否激活
4. 所有依赖是否已安装

---

**项目完成时间**：2026-05-22  
**类型**：Flask Web 应用  
**版本**：v1.0
