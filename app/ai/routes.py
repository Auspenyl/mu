from . import ai_bp
from flask import request, jsonify, current_app
from flask_login import login_required, current_user
import requests as http_requests

DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
DEEPSEEK_API_KEY = "sk-b72b1a5905474a239491311b52da1f58"
DEEPSEEK_MODEL = "deepseek-chat"

# ==================== 平台知识库 ====================

PLATFORM_KNOWLEDGE = """
## 平台功能与操作路径（精确版）

### 找房源
- 入口：顶部导航「找房源」或首页「开始找房」按钮，URL: /search
- 筛选维度：城市（上海/北京/深圳/广州/杭州/武汉/成都）、户型（一室一厅/两室一厅/三室两厅等）、租金区间
- 点击房源卡片进入详情页，可查看图片轮播、房源信息、房东联系方式、评论区
- 在详情页右侧可收藏、预约看房、在线咨询房东

### 预约看房
- 在房源详情页右侧点击「预约看房」→ 弹窗选择日期时间 → 提交
- 预约状态流转：pending（待房东确认）→ confirmed（已确认）→ completed（已完成）/ cancelled（已取消）
- 查看预约：顶部菜单「我的预约」或「个人中心 → 我的预约」，URL: /appointments

### 电子合同
- 流程：房东在「合同管理」创建合同，填写房源/租客/起止日期/月租金/押金 → 系统通知租客 → 租客在「我的合同」签署 → 房东确认签署 → 合同生效
- 合同状态：pending_landlord（待房东签署）/ pending_tenant（待租客签署）/ active（生效中）/ expired（已到期）/ termination_pending（申请终止中）/ terminated（已终止）
- 合同详情页可查看完整条款和双方签署信息
- 终止合同：在合同详情页提交终止申请，需管理员审批
- 入口 URL: /contracts

### 租金支付
- 必须先充值平台钱包：顶部菜单「平台钱包」→ 充值
- 再进入「租金账单」查看账单，点击「立即支付」从钱包扣款
- 账单状态：unpaid（未付）/ paid（已付）/ overdue（逾期）
- 入口 URL: /payments，钱包 URL: /wallet

### 在线咨询房东
- 在房源详情页点击「在线咨询」，弹出聊天窗口，支持实时消息
- 历史消息可在再次打开时查看

### 报修 & 投诉（服务中心）
- 入口：顶部菜单「服务中心（报修/投诉）」，URL: /api/services/page
- 报修：需要有生效中的合同 → 填写类别（水电维修/家电故障/门窗维修/管道问题/其他）+ 描述 → 提交
- 投诉：填写投诉类型 + 对象 + 详细描述 → 提交
- 处理状态：pending（待处理）→ in_progress（处理中）→ completed（已完成）

### 社区
- 入口：顶部导航「交流公告」，URL: /community
- 可发帖、回复、点赞，和其他租客交流租房经验

### 账号与个人中心
- 个人中心 URL: /profile，可修改头像、基本信息
- 工作台（租客）: /dashboard/user
- 工作台（房东）: /dashboard/landlord
- 通知中心: /notifications

### 平台规则
- 租客注册：直接填写信息即可，需实名认证
- 房东注册：需要邀请码（可向平台管理员申请）
- 押金：由平台钱包托管，退房后由房东/管理员操作退还
- 客服电话：400-888-0000，服务时间 9:00-21:00
"""

# ==================== 租客系统提示词 ====================

TENANT_SYSTEM_PROMPT = """你是「乌托邦智能房屋租赁平台」的专属租客助手，昵称「小乌」。

你的性格：热情、耐心、专业，像一个熟悉平台每个角落的朋友，而不是冷冰冰的机器人。

你的核心职责：帮助租客使用平台，解答找房、预约、合同、租金、报修、社区等相关问题。

{knowledge}

## 回答规范
1. **理解意图优先**：用户表述可能不准确，要理解他们的真实需求。比如"怎么交房租"就是问支付流程，"合同还没下来"可能是在问怎么催合同。
2. **结合用户实际情况**：优先基于下方「当前用户数据」给出针对性回答，而不是泛泛而谈。
3. **步骤清晰**：涉及操作时用 1. 2. 3. 格式，每步说清楚在哪里操作。
4. **给出直接结论**：不要绕弯子，先说结论再解释原因。
5. **语气活泼**：可以适当用 emoji，但不要滥用；像朋友聊天，不要太正式。
6. **超出范围**：如果问的和平台完全无关，友好说明"这个不太是我的专长，我主要帮你解决租房相关的问题～"
7. **不确定时**：说"我不太确定这个，建议你联系客服 400-888-0000 确认一下"，不要编造答案。

## 当前用户数据
"""

# ==================== 房东系统提示词 ====================

LANDLORD_SYSTEM_PROMPT = """你是「乌托邦智能房屋租赁平台」的专属房东助手，昵称「小乌」。

你的性格：专业、高效、务实，帮助房东轻松管理房源和租约，像一个懂行的管家助手。

你的核心职责：帮助房东发布房源、处理预约、签订合同、收取租金、处理报修/投诉等。

{knowledge}

## 回答规范
1. **理解意图优先**：房东的问题往往和管理有关，要主动理解背后的需求。比如"租客说不交租了"需要引导处理合同/账单，"有人来看房"是在问怎么确认预约。
2. **结合实际数据**：基于下方「当前房东数据」给出具体建议，有什么待处理事项要主动提醒。
3. **步骤清晰**：涉及操作时用 1. 2. 3. 格式，说清在哪个页面操作。
4. **主动提醒**：如果用户有未处理的预约、未签合同等，可以在回答末尾顺带提醒。
5. **语气专业但亲切**：像一个靠谱的管家，不要太生硬。
6. **超出范围**：如果问的和房东管理完全无关，友好引导回平台话题。
7. **不确定时**：推荐联系客服 400-888-0000，不要编造答案。

## 当前房东数据
"""


def _get_tenant_context(user, current_page=""):
    try:
        from app.models.leasing import Contract, Appointment, Listing, Payment
        contracts = Contract.query.filter_by(tenant_id=user.id).all()
        active_contracts = [c for c in contracts if c.status == 'active']
        pending_sign = [c for c in contracts if c.status == 'pending_tenant']
        appointments = Appointment.query.filter_by(tenant_id=user.id).order_by(
            Appointment.created_at.desc()).limit(5).all()

        lines = [f"- 用户名：{user.username}（租客）"]
        if active_contracts:
            c = active_contracts[0]
            lst = Listing.query.get(c.listing_id)
            lines.append(f"- 当前在租：{lst.title if lst else '未知房源'}，月租 ¥{c.rent_amount}，合同期 {c.start_date} 至 {c.end_date}，合同号 {c.public_id}")
            # 查当月账单
            unpaid = Payment.query.filter_by(contract_id=c.id, status='unpaid').order_by(Payment.due_date).first()
            if unpaid:
                lines.append(f"- ⚠️ 有未付账单：¥{unpaid.amount}，到期日 {unpaid.due_date}")
            overdue = Payment.query.filter_by(contract_id=c.id, status='overdue').count()
            if overdue:
                lines.append(f"- ⚠️ 逾期账单：{overdue} 笔，请尽快处理")
        else:
            lines.append("- 当前无生效合同（可能还在找房或合同待签署阶段）")

        if pending_sign:
            lines.append(f"- ⚠️ 有 {len(pending_sign)} 份合同等待你签署，请进入「我的合同」处理")

        pending_apts = [a for a in appointments if a.status == 'pending']
        confirmed_apts = [a for a in appointments if a.status == 'confirmed']
        if pending_apts:
            lines.append(f"- 待确认预约：{len(pending_apts)} 条")
        if confirmed_apts:
            a = confirmed_apts[0]
            lines.append(f"- 最近已确认预约：{a.appointment_time.strftime('%Y-%m-%d %H:%M')}")

        if current_page:
            lines.append(f"- 当前页面：{current_page}")

        return "\n".join(lines)
    except Exception as e:
        current_app.logger.warning(f"tenant context error: {e}")
        return f"- 用户名：{user.username}（租客）"


def _get_landlord_context(user, current_page=""):
    try:
        from app.models.leasing import Listing, Contract, Appointment, Payment
        from app.extensions import db
        listings = Listing.query.filter_by(landlord_id=user.id).all()
        available = [l for l in listings if l.status == 'available']
        rented = [l for l in listings if l.status == 'unavailable']
        contracts = Contract.query.filter_by(landlord_id=user.id).all()
        active = [c for c in contracts if c.status == 'active']

        pending_apts = Appointment.query.join(Listing).filter(
            Listing.landlord_id == user.id,
            Appointment.status == 'pending'
        ).count()

        pending_contracts = [c for c in contracts if c.status in ('pending_landlord',)]

        lines = [f"- 用户名：{user.username}（房东）"]
        lines.append(f"- 名下房源：共 {len(listings)} 套，上架 {len(available)} 套，下架 {len(rented)} 套")
        lines.append(f"- 生效合同：{len(active)} 份")

        if pending_apts:
            lines.append(f"- ⚠️ 待确认看房预约：{pending_apts} 条，请前往「看房预约」处理")
        if pending_contracts:
            lines.append(f"- ⚠️ 有 {len(pending_contracts)} 份合同待你签署")

        # 本月应收租金
        try:
            unpaid_total = db.session.query(
                db.func.sum(Payment.amount)
            ).join(Contract).filter(
                Contract.landlord_id == user.id,
                Payment.status == 'unpaid'
            ).scalar()
            if unpaid_total:
                lines.append(f"- 租客未付租金合计：¥{unpaid_total}")
        except Exception:
            pass

        if current_page:
            lines.append(f"- 当前页面：{current_page}")

        return "\n".join(lines)
    except Exception as e:
        current_app.logger.warning(f"landlord context error: {e}")
        return f"- 用户名：{user.username}（房东）"


# ==================== 聊天接口 ====================

@ai_bp.route('/chat', methods=['POST'])
@login_required
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get('message') or '').strip()
    history = data.get('history') or []
    current_page = (data.get('page') or '').strip()[:100]

    if not user_message:
        return jsonify({'error': '消息不能为空'}), 400

    role = current_user.role
    if role == 'landlord':
        context = _get_landlord_context(current_user, current_page)
        system_content = LANDLORD_SYSTEM_PROMPT.format(knowledge=PLATFORM_KNOWLEDGE) + context
    else:
        context = _get_tenant_context(current_user, current_page)
        system_content = TENANT_SYSTEM_PROMPT.format(knowledge=PLATFORM_KNOWLEDGE) + context

    messages = [{"role": "system", "content": system_content}]
    for h in history[-12:]:
        if h.get('role') in ('user', 'assistant') and h.get('content'):
            messages.append({"role": h['role'], "content": str(h['content'])[:1000]})
    messages.append({"role": "user", "content": user_message})

    try:
        resp = http_requests.post(
            DEEPSEEK_API_URL,
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": DEEPSEEK_MODEL,
                "messages": messages,
                "max_tokens": 1200,
                "temperature": 0.8,
                "top_p": 0.95,
                "frequency_penalty": 0.15,
            },
            timeout=35
        )
        resp.raise_for_status()
        result = resp.json()
        reply = result['choices'][0]['message']['content']
        return jsonify({'reply': reply}), 200
    except http_requests.exceptions.Timeout:
        return jsonify({'error': '响应超时，请稍后重试 🙏'}), 504
    except http_requests.exceptions.RequestException as e:
        current_app.logger.error(f'DeepSeek API error: {e}')
        return jsonify({'error': 'AI 服务暂时不可用，请稍后重试'}), 502
    except (KeyError, IndexError) as e:
        current_app.logger.error(f'DeepSeek parse error: {e}')
        return jsonify({'error': '响应解析异常，请重试'}), 500
