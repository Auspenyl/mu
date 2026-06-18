# 平台钱包系统 - 功能说明

## 📋 系统概述

平台钱包是Smart Rental应用的核心支付工具，用户可以通过钱包进行充值、提现、以及支付租金等操作。

### 系统架构

```
User (用户)
  ↓ (1对1)
Wallet (钱包)
  ↓ (1对多)
WalletTransaction (交易记录)
```

## 🗂️ 数据模型

### 1. Wallet 模型 (`app/models/leasing.py`)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| user_id | Integer | 用户ID (外键，唯一) |
| balance | Decimal(12,2) | 当前余额 |
| total_recharge | Decimal(12,2) | 累计充值金额 |
| total_withdraw | Decimal(12,2) | 累计提现金额 |
| total_spent | Decimal(12,2) | 累计消费金额 |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间 |

**特点：**
- 每个用户拥有一个钱包（1对1关系）
- 自动跟踪余额变化和统计数据

### 2. WalletTransaction 模型 (`app/models/leasing.py`)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| wallet_id | Integer | 钱包ID (外键) |
| transaction_type | String(20) | 交易类型: recharge/withdraw/payment/refund |
| amount | Decimal(12,2) | 交易金额 |
| balance_before | Decimal(12,2) | 交易前余额 |
| balance_after | Decimal(12,2) | 交易后余额 |
| related_id | Integer | 关联业务ID (支付ID等) |
| related_type | String(50) | 关联业务类型 (payment等) |
| status | String(20) | 交易状态: pending/completed/failed/cancelled |
| description | String(255) | 交易描述 |
| created_at | DateTime | 创建时间 |
| completed_at | DateTime | 完成时间 |

**特点：**
- 完整记录所有钱包操作
- 支持交易可追溯性
- 自动计算余额变化

## 🔧 API 端点

### 基础信息接口

#### 获取钱包信息
```
GET /wallet/info
```

**响应示例：**
```json
{
    "balance": 500.00,
    "total_recharge": 1000.00,
    "total_withdraw": 200.00,
    "total_spent": 300.00,
    "created_at": "2026-05-31T10:00:00",
    "updated_at": "2026-05-31T14:30:00"
}
```

#### 获取余额（简版）
```
GET /wallet/balance
```

**响应示例：**
```json
{
    "balance": 500.00
}
```

### 交易接口

#### 获取交易记录
```
GET /wallet/transactions?page=1&per_page=20&type=recharge
```

**查询参数：**
- `page` (int): 页码，默认1
- `per_page` (int): 每页记录数，默认20
- `type` (str): 交易类型过滤 (可选)

**响应示例：**
```json
{
    "total": 50,
    "pages": 3,
    "current_page": 1,
    "per_page": 20,
    "transactions": [
        {
            "id": 1,
            "transaction_type": "recharge",
            "amount": 100.00,
            "balance_before": 0.00,
            "balance_after": 100.00,
            "status": "completed",
            "description": "充值 ¥100.00",
            "created_at": "2026-05-31T10:00:00"
        }
    ]
}
```

### 充值接口

#### 钱包充值
```
POST /wallet/recharge
Content-Type: application/json

{
    "amount": 100.00
}
```

**响应示例：**
```json
{
    "message": "充值成功",
    "transaction": { ... },
    "balance": 600.00
}
```

**验证规则：**
- 金额必须 > 0
- 单次上限 ¥999,999.99

### 提现接口

#### 申请提现
```
POST /wallet/withdraw
Content-Type: application/json

{
    "amount": 50.00
}
```

**响应示例：**
```json
{
    "message": "提现申请已提交，预计1-2个工作日到账",
    "transaction": { ... },
    "balance": 550.00
}
```

**验证规则：**
- 金额必须 > 0
- 不能超过当前余额
- 单次上限 ¥999,999.99

### 支付接口

#### 使用钱包支付租金
```
POST /wallet/payment/<payment_id>
```

**响应示例：**
```json
{
    "message": "租金支付成功",
    "transaction": { ... },
    "balance": 450.00
}
```

**错误情况：**
- 409: 余额不足或合同已失效
- 403: 权限不足

## 🎨 前端界面

### 钱包页面 (`/wallet`)

**位置：** 导航菜单 → 个人中心 → 平台钱包

**功能模块：**

1. **余额卡片**
   - 显示当前余额
   - 显示累计充值、提现、消费统计
   - 快速充值/提现入口

2. **充值功能**
   - 自定义金额输入
   - 快速充值快捷键 (¥100, ¥500, ¥1000等)
   - 实时金额验证

3. **提现功能**
   - 自定义金额输入
   - 支持多种提现方式选择
   - 1-2工作日到账提示

4. **交易记录**
   - 按类型筛选 (充值/提现/支付/退款)
   - 分页显示
   - 显示余额变化趋势

### 支付页面集成

**位置：** /payments

**集成内容：**
- 钱包余额显示和自动刷新
- 支付前余额检查
- 余额不足时显示友好提示
- 支付后自动更新余额

## 🔄 支付流程优化

### 原支付流程
```
支付账单 → 直接更新账单状态为paid
```

### 新支付流程
```
支付账单 
  ↓
检查钱包余额是否充足
  ↓
从钱包扣款
  ↓
创建交易记录
  ↓
更新账单状态为paid
  ↓
刷新钱包余额显示
```

## 📊 交易类型说明

| 类型 | 说明 | 余额变化 | 应用场景 |
|------|------|--------|--------|
| recharge | 充值 | + | 用户向钱包充值 |
| withdraw | 提现 | - | 用户提现到银行卡 |
| payment | 支付 | - | 支付租金/服务费 |
| refund | 退款 | + | 退款到钱包 |
| transfer | 转账 | ±  | 平台内转账 (预留) |

## 🛡️ 安全机制

1. **权限验证**
   - 用户只能操作自己的钱包
   - 支付操作需要用户身份验证

2. **金额验证**
   - 所有金额必须 > 0
   - 提现金额 ≤ 当前余额
   - 金额上限检查

3. **业务约束**
   - 只有active状态的合同才能支付
   - 已支付的账单不能重复支付
   - 交易状态不可回溯

4. **数据完整性**
   - 所有交易均记录
   - 余额前后值必须一致
   - 关联信息完整

## 📈 使用示例

### Python - 创建并为用户充值

```python
from app.models import User, Wallet, WalletTransaction
from decimal import Decimal

user = User.query.filter_by(username='tenant1').first()
wallet = Wallet(
    user_id=user.id,
    balance=Decimal('0')
)
db.session.add(wallet)
db.session.flush()

# 记录充值交易
transaction = WalletTransaction(
    wallet_id=wallet.id,
    transaction_type='recharge',
    amount=Decimal('100.00'),
    balance_before=wallet.balance,
    balance_after=wallet.balance + Decimal('100.00'),
    description='用户充值',
    status='completed'
)
wallet.balance += Decimal('100.00')
wallet.total_recharge += Decimal('100.00')

db.session.add(transaction)
db.session.commit()
```

### JavaScript - 获取钱包余额

```javascript
fetch('/wallet/balance')
    .then(response => response.json())
    .then(data => {
        console.log('钱包余额:', data.balance);
        updateWalletDisplay(data.balance);
    });
```

### JavaScript - 充值

```javascript
fetch('/wallet/recharge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ amount: 500.00 })
})
.then(response => response.json())
.then(data => {
    if (data.error) {
        alert('充值失败: ' + data.error);
    } else {
        alert('充值成功! 余额: ¥' + data.balance);
    }
});
```

## 🧪 测试

运行单元测试验证功能：
```bash
python test_wallet_system.py
```

## 📝 常见问题

### Q: 我充值后看不到余额？
A: 请刷新页面或点击"管理钱包"重新加载。

### Q: 提现需要多长时间？
A: 提现申请提交后，预计1-2个工作日到账，具体取决于银行处理时间。

### Q: 我支付租金时提示余额不足怎么办？
A: 请先在钱包页面充值，然后重新进行支付操作。

### Q: 支付失败了，钱会退回吗？
A: 如果支付过程中出现错误，余额不会被扣款。如果已扣款，请联系客服处理退款。

## 🔮 未来计划

1. ✅ 基础充值/提现功能
2. ✅ 支付集成
3. ⏳ 支付宝/微信集成
4. ⏳ 自动还款功能
5. ⏳ 优惠券支持
6. ⏳ 账单分期付款
7. ⏳ 钱包互转

---

**最后更新:** 2026-05-31  
**版本:** 1.0.0
