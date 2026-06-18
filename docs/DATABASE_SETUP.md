# 数据库配置指南 (MySQL)

## 📋 概述

乌托邦智能房屋租赁系统使用 **MySQL** 作为生产和开发环境的唯一数据库。不再支持 SQLite。

---

## ✅ 系统要求

- **MySQL 版本**：5.7 或更高
- **Python 驱动**：PyMySQL 1.1.0（已在 requirements.txt 中）
- **连接方式**：mysql+pymysql://

---

## 🔧 MySQL 安装与启动

### Windows（使用 MySQL 社区版）

1. **下载并安装**
   - 访问 https://dev.mysql.com/downloads/mysql/
   - 选择适合你的版本并安装

2. **检查 MySQL 是否运行**
   ```powershell
   # 检查 MySQL 服务状态
   Get-Service MySQL* | Format-Table
   ```

3. **启动 MySQL 服务**
   ```powershell
   # 如果服务未启动
   Start-Service MySQL80
   ```

4. **修改默认密码（首次登录）**
   ```powershell
   mysql -u root -p
   # 输入临时密码，然后修改
   ALTER USER 'root'@'localhost' IDENTIFIED BY 'your_new_password';
   FLUSH PRIVILEGES;
   ```

### macOS（使用 Homebrew）

```bash
# 安装 MySQL
brew install mysql

# 启动 MySQL 服务
brew services start mysql

# 首次登录修改密码
mysql -u root
```

### Linux（使用 apt 或 yum）

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install mysql-server

# CentOS/RHEL
sudo yum install mysql-server

# 启动服务
sudo systemctl start mysql
sudo systemctl enable mysql
```

---

## 🗄️ 数据库初始化

### 步骤 1：创建数据库

```bash
# 使用 MySQL 客户端连接
mysql -u root -p

# 创建数据库
CREATE DATABASE smart_rental CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 验证创建成功
SHOW DATABASES;
```

### 步骤 2：配置环境变量

1. 复制 `.env.example` 为 `.env`：
   ```bash
   cp .env.example .env
   ```

2. 修改 `.env` 文件中的 `DATABASE_URL`：
   ```
   DATABASE_URL=mysql+pymysql://username:password@127.0.0.1:3306/smart_rental
   ```

   - `username` - 通常是 `root`
   - `password` - MySQL 用户密码
   - `127.0.0.1` - 数据库服务器地址
   - `3306` - MySQL 默认端口
   - `smart_rental` - 数据库名称

### 步骤 3：运行初始化脚本

```bash
# 激活虚拟环境
.\venv\Scripts\activate        # Windows PowerShell
source venv/bin/activate       # macOS/Linux

# 运行初始化脚本（创建表并插入测试数据）
python init_db.py
```

输出示例：
```
============================================================
🚀 正在初始化数据库 (Smart Rental)...
============================================================

📊 创建所有数据表...
✅ 数据表创建完毕！

👤 创建测试用户...
✅ 测试用户创建完毕！

🏠 正在导入测试房源数据...
✅ 成功导入 10 条房源数据！

✅ 数据库初始化完成！现在你可以登录了！
```

---

## 🚀 启动应用

```bash
# 激活虚拟环境（如尚未激活）
.\venv\Scripts\activate        # Windows PowerShell

# 启动应用
python run.py
```

应用将在 `http://127.0.0.1:5000` 启动。

### 测试账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |
| landlord1 | 123456 | 房东 |
| landlord2 | 123456 | 房东 |
| tenant1 | 123456 | 租客 |

---

## 🔄 数据库迁移（使用 Alembic）

如果修改了数据模型，需要创建新的迁移：

```bash
# 自动生成迁移文件
python -m flask db migrate -m "描述你的改动"

# 应用迁移
python -m flask db upgrade

# 回滚迁移（如有需要）
python -m flask db downgrade
```

---

## ❌ SQLite 已废弃

**重要：** 本项目不再支持 SQLite。

- ❌ 不会自动创建 SQLite 文件
- ❌ SQLite 数据库文件（.db）已被删除
- ❌ 所有配置强制使用 MySQL

如果你看到项目中有任何 SQLite 相关的代码，请立即报告。

---

## 🔍 故障排除

### 连接错误：`Access denied for user 'root'@'localhost'`

```
解决方案：检查密码是否正确。如果忘记密码，需要重置 MySQL root 密码。
```

### 错误：`No such table: 'users'`

```
解决方案：运行 `python init_db.py` 创建数据库表。
```

### 错误：`2003: Can't connect to MySQL server`

```
解决方案：
1. 检查 MySQL 服务是否运行
2. 检查数据库地址和端口是否正确
3. 检查防火墙是否阻止了连接
```

### 错误：`Unknown database 'smart_rental'`

```
解决方案：使用以下命令手动创建数据库：
CREATE DATABASE smart_rental CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

## 📊 验证数据库连接

运行以下命令验证 MySQL 连接是否正确：

```bash
# Python 快速测试
python -c "from app import create_app; app = create_app(); print(f'数据库连接：{app.config[\"SQLALCHEMY_DATABASE_URI\"]}')"
```

输出应该显示你的 MySQL 连接字符串：
```
数据库连接：mysql+pymysql://root:password@127.0.0.1:3306/smart_rental
```

---

## 🔐 生产环境建议

1. **使用强密码** - 不要使用默认密码
2. **限制访问** - 只允许应用服务器连接
3. **启用 SSL** - 使用加密连接
4. **备份策略** - 定期备份数据库
5. **监控日志** - 定期检查 MySQL 错误日志

---

## 📚 参考文档

- [MySQL 官方文档](https://dev.mysql.com/doc/)
- [PyMySQL 文档](https://pymysql.readthedocs.io/)
- [Flask-SQLAlchemy 文档](https://flask-sqlalchemy.palletsprojects.com/)
- [SQLAlchemy 文档](https://docs.sqlalchemy.org/)

---

**文档更新时间**：2026-05-26  
**数据库版本**：MySQL 5.7+  
**驱动版本**：PyMySQL 1.1.0
