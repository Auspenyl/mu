from datetime import datetime
from decimal import Decimal
from flask import jsonify, request
from flask_login import current_user, login_required
from app.extensions import db
from app.models import Wallet, WalletTransaction, User
from . import wallet


def _get_or_create_wallet(user: User) -> Wallet:
    """确保用户拥有钱包"""
    if not user.wallet:
        new_wallet = Wallet(
            user_id=user.id,
            balance=Decimal('0'),
            total_recharge=Decimal('0'),
            total_withdraw=Decimal('0'),
            total_spent=Decimal('0'),
        )
        db.session.add(new_wallet)
        db.session.commit()
        return new_wallet
    return user.wallet


def _record_transaction(wallet: Wallet, transaction_type: str, amount: Decimal, 
                       related_id=None, related_type=None, description=None):
    """记录钱包交易"""
    balance_before = wallet.balance
    
    # 根据交易类型更新余额和统计
    if transaction_type == 'recharge':
        wallet.balance += amount
        wallet.total_recharge += amount
    elif transaction_type == 'withdraw':
        wallet.balance -= amount
        wallet.total_withdraw += amount
    elif transaction_type == 'payment':
        wallet.balance -= amount
        wallet.total_spent += amount
    elif transaction_type == 'refund':
        wallet.balance += amount
    
    balance_after = wallet.balance
    
    # 创建交易记录
    transaction = WalletTransaction(
        wallet_id=wallet.id,
        transaction_type=transaction_type,
        amount=amount,
        balance_before=balance_before,
        balance_after=balance_after,
        related_id=related_id,
        related_type=related_type,
        description=description or f'{transaction_type}交易',
        status='completed',
        completed_at=datetime.utcnow()
    )
    
    db.session.add(transaction)
    wallet.updated_at = datetime.utcnow()
    db.session.commit()
    
    return transaction


def _serialize_transaction(transaction: WalletTransaction) -> dict:
    """序列化交易记录"""
    return {
        'id': transaction.id,
        'transaction_type': transaction.transaction_type,
        'amount': float(transaction.amount),
        'balance_before': float(transaction.balance_before),
        'balance_after': float(transaction.balance_after),
        'related_id': transaction.related_id,
        'related_type': transaction.related_type,
        'status': transaction.status,
        'description': transaction.description,
        'created_at': transaction.created_at.isoformat(),
        'completed_at': transaction.completed_at.isoformat() if transaction.completed_at else None,
    }


@wallet.route('/info', methods=['GET'])
@login_required
def get_wallet_info():
    """获取钱包信息"""
    user_wallet = _get_or_create_wallet(current_user)
    
    return jsonify({
        'balance': float(user_wallet.balance),
        'total_recharge': float(user_wallet.total_recharge),
        'total_withdraw': float(user_wallet.total_withdraw),
        'total_spent': float(user_wallet.total_spent),
        'created_at': user_wallet.created_at.isoformat(),
        'updated_at': user_wallet.updated_at.isoformat(),
    }), 200


@wallet.route('/balance', methods=['GET'])
@login_required
def get_balance():
    """获取钱包余额（简版）"""
    user_wallet = _get_or_create_wallet(current_user)
    return jsonify({'balance': float(user_wallet.balance)}), 200


@wallet.route('/transactions', methods=['GET'])
@login_required
def list_transactions():
    """获取交易记录"""
    user_wallet = _get_or_create_wallet(current_user)
    
    # 支持分页参数
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # 支持按类型筛选
    transaction_type = request.args.get('type', None)
    
    query = WalletTransaction.query.filter_by(wallet_id=user_wallet.id)
    if transaction_type:
        query = query.filter_by(transaction_type=transaction_type)
    
    pagination = query.order_by(WalletTransaction.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page,
        'per_page': per_page,
        'transactions': [_serialize_transaction(t) for t in pagination.items],
    }), 200


@wallet.route('/recharge', methods=['POST'])
@login_required
def recharge():
    """钱包充值"""
    data = request.get_json()
    
    if not data or 'amount' not in data:
        return jsonify({'error': '缺少必要参数 amount'}), 400
    
    try:
        amount = Decimal(str(data.get('amount')))
    except (ValueError, TypeError):
        return jsonify({'error': '金额格式错误'}), 400
    
    if amount <= 0:
        return jsonify({'error': '充值金额必须大于0'}), 400
    
    if amount > Decimal('999999.99'):
        return jsonify({'error': '单次充值上限为 ¥999,999.99'}), 400
    
    # 实际应用中此处需要调用第三方支付接口（支付宝、微信等）
    # 这里仅为演示，直接将金额加入钱包
    user_wallet = _get_or_create_wallet(current_user)
    transaction = _record_transaction(
        user_wallet,
        'recharge',
        amount,
        description=f'充值 ¥{amount}'
    )
    
    return jsonify({
        'message': '充值成功',
        'transaction': _serialize_transaction(transaction),
        'balance': float(user_wallet.balance),
    }), 200


@wallet.route('/withdraw', methods=['POST'])
@login_required
def withdraw():
    """钱包提现"""
    data = request.get_json()
    
    if not data or 'amount' not in data:
        return jsonify({'error': '缺少必要参数 amount'}), 400
    
    try:
        amount = Decimal(str(data.get('amount')))
    except (ValueError, TypeError):
        return jsonify({'error': '金额格式错误'}), 400
    
    if amount <= 0:
        return jsonify({'error': '提现金额必须大于0'}), 400
    
    user_wallet = _get_or_create_wallet(current_user)
    
    if user_wallet.balance < amount:
        return jsonify({'error': f'余额不足，当前余额 ¥{user_wallet.balance}'}), 409
    
    if amount > Decimal('999999.99'):
        return jsonify({'error': '单次提现上限为 ¥999,999.99'}), 400
    
    # 实际应用中此处需要校验银行卡、身份等信息
    # 这里仅为演示，直接扣款
    transaction = _record_transaction(
        user_wallet,
        'withdraw',
        amount,
        description=f'提现 ¥{amount}'
    )
    
    return jsonify({
        'message': '提现申请已提交，预计1-2个工作日到账',
        'transaction': _serialize_transaction(transaction),
        'balance': float(user_wallet.balance),
    }), 200


@wallet.route('/payment/<int:payment_id>', methods=['POST'])
@login_required
def pay_with_wallet(payment_id):
    """使用钱包支付租金
    
    这是一个内部API，由支付模块调用，用户无法直接调用
    """
    from app.models import Payment, Contract
    
    payment = Payment.query.get_or_404(payment_id)
    contract = Contract.query.get(payment.contract_id)
    
    if not contract or current_user.id != contract.tenant_id:
        return jsonify({'error': '只有合同租客才能使用此接口'}), 403
    
    if contract.status != 'active':
        return jsonify({'error': f'该合同已{contract.status}，无法支付'}), 409
    
    if payment.status == 'paid':
        return jsonify({'error': '该账单已支付'}), 409
    
    user_wallet = _get_or_create_wallet(current_user)
    
    if user_wallet.balance < Decimal(str(payment.amount)):
        return jsonify({'error': f'钱包余额不足，需要 ¥{payment.amount}，当前余额 ¥{user_wallet.balance}'}), 409
    
    # 从钱包扣款
    transaction = _record_transaction(
        user_wallet,
        'payment',
        Decimal(str(payment.amount)),
        related_id=payment.id,
        related_type='payment',
        description=f'支付合同 #{contract.public_id} 的租金'
    )
    
    # 更新支付记录
    payment.status = 'paid'
    payment.payment_date = datetime.utcnow()
    db.session.commit()
    
    return jsonify({
        'message': '租金支付成功',
        'transaction': _serialize_transaction(transaction),
        'balance': float(user_wallet.balance),
    }), 200
