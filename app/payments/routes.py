from datetime import datetime, timedelta
from decimal import Decimal

from flask import jsonify
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Contract, Payment
from . import payments

ERROR_NO_ACCESS = '无权限查看'


def _can_access_contract(contract: Contract) -> bool:
    return current_user.role == 'admin' or current_user.id in [contract.tenant_id, contract.landlord_id]


def _payment_schedule(contract: Contract) -> list:
    """按月为单位生成账单截止日期。"""
    schedule = []
    current_date = contract.start_date
    while current_date < contract.end_date:
        # 往后推一个月（假设每月30天）
        next_date = current_date + timedelta(days=30)
        # 如果下一个月的日期超过合同结束日期，则使用结束日期
        due_date = min(next_date, contract.end_date)
        schedule.append(due_date)
        current_date = next_date
    return schedule


def _ensure_contract_payments(contract: Contract) -> int:
    """确保合同拥有完整的账单，返回新生成数量。"""
    existing_payments = Payment.query.filter_by(contract_id=contract.id).all()
    existing_due_dates = {payment.due_date for payment in existing_payments}
    created = 0

    for due_date in _payment_schedule(contract):
        if due_date in existing_due_dates:
            continue
        db.session.add(
            Payment(
                contract_id=contract.id,
                amount=contract.rent_amount,
                due_date=due_date,
                status='unpaid',
            )
        )
        created += 1

    if created:
        db.session.commit()

    return created


def _serialize_payment(payment: Payment) -> dict:
    return {
        'id': payment.id,
        'contract_id': payment.contract_id,
        'amount': float(payment.amount),
        'status': payment.status,
        'due_date': payment.due_date.isoformat(),
        'payment_date': payment.payment_date.isoformat() if payment.payment_date else None,
        'created_at': payment.created_at.strftime('%Y-%m-%d %H:%M:%S') if payment.created_at else None,
    }


def _serialize_contract(contract: Contract) -> dict:
    payments_list = Payment.query.filter_by(contract_id=contract.id).all()
    unpaid_total = sum(Decimal(payment.amount) for payment in payments_list if payment.status == 'unpaid')
    paid_total = sum(Decimal(payment.amount) for payment in payments_list if payment.status == 'paid')
    overdue_total = sum(Decimal(payment.amount) for payment in payments_list if payment.status == 'overdue')

    return {
        'id': contract.id,
        'public_id': contract.public_id,
        'listing_id': contract.listing_id,
        'listing_public_id': contract.listing.public_id if contract.listing else None,
        'listing_title': contract.listing.title if contract.listing else None,
        'tenant_id': contract.tenant_id,
        'tenant_name': contract.tenant.real_name or contract.tenant.username if contract.tenant else None,
        'landlord_id': contract.landlord_id,
        'landlord_name': contract.landlord.real_name or contract.landlord.username if contract.landlord else None,
        'start_date': contract.start_date.isoformat(),
        'end_date': contract.end_date.isoformat(),
        'rent_amount': float(contract.rent_amount),
        'deposit_amount': float(contract.deposit_amount),
        'status': contract.status,
        'payment_count': len(payments_list),
        'unpaid_count': sum(1 for payment in payments_list if payment.status == 'unpaid'),
        'paid_count': sum(1 for payment in payments_list if payment.status == 'paid'),
        'overdue_count': sum(1 for payment in payments_list if payment.status == 'overdue'),
        'unpaid_total': float(unpaid_total),
        'paid_total': float(paid_total),
        'overdue_total': float(overdue_total),
        'created_at': contract.created_at.strftime('%Y-%m-%d %H:%M:%S') if contract.created_at else None,
    }


@payments.route('/contracts', methods=['GET'])
@login_required
def list_accessible_contracts():
    """获取当前用户可访问的合同列表，用于租金账单首页。"""
    if current_user.role == 'landlord':
        contracts_list = Contract.query.filter_by(landlord_id=current_user.id).order_by(Contract.created_at.desc()).all()
    elif current_user.role == 'tenant':
        contracts_list = Contract.query.filter_by(tenant_id=current_user.id).order_by(Contract.created_at.desc()).all()
    elif current_user.role == 'admin':
        contracts_list = Contract.query.order_by(Contract.created_at.desc()).all()
    else:
        return jsonify({'error': '无权限查看'}), 403

    contracts_result = []
    for contract in contracts_list:
        contracts_result.append(_serialize_contract(contract))

    return jsonify({'total': len(contracts_result), 'contracts': contracts_result}), 200


@payments.route('/contract/<int:contract_id>', methods=['GET'])
@login_required
def list_payments(contract_id):
    """获取合同的租金账单列表"""
    contract = Contract.query.get_or_404(contract_id)

    if not _can_access_contract(contract):
        return jsonify({'error': ERROR_NO_ACCESS}), 403

    created_count = _ensure_contract_payments(contract)
    payments_list = Payment.query.filter_by(contract_id=contract_id).order_by(Payment.due_date.asc(), Payment.id.asc()).all()

    return jsonify({
        'created_count': created_count,
        'total': len(payments_list),
        'contract': _serialize_contract(contract),
        'payments': [_serialize_payment(payment) for payment in payments_list],
    }), 200


@payments.route('/contracts/<int:contract_id>/generate', methods=['POST'])
@login_required
def generate_contract_payments(contract_id):
    """为合同补生成账单（用于历史数据回填或手动补账）。"""
    contract = Contract.query.get_or_404(contract_id)

    if not _can_access_contract(contract):
        return jsonify({'error': '无权限操作'}), 403

    if current_user.role not in ['landlord', 'admin']:
        return jsonify({'error': '只有房东或管理员可以补生成账单'}), 403

    created_count = _ensure_contract_payments(contract)
    payments_list = Payment.query.filter_by(contract_id=contract.id).order_by(Payment.due_date.asc(), Payment.id.asc()).all()

    return jsonify({
        'message': '账单补生成完成' if created_count else '账单已存在，无需补生成',
        'created_count': created_count,
        'total': len(payments_list),
        'payments': [_serialize_payment(payment) for payment in payments_list],
    }), 200


@payments.route('/<int:payment_id>', methods=['GET'])
@login_required
def get_payment(payment_id):
    """获取租金账单详情"""
    payment = Payment.query.get_or_404(payment_id)
    contract = Contract.query.get(payment.contract_id)

    if not contract or not _can_access_contract(contract):
        return jsonify({'error': ERROR_NO_ACCESS}), 403

    return jsonify(_serialize_payment(payment)), 200


@payments.route('/<int:payment_id>/pay', methods=['PUT'])
@login_required
def pay_rent(payment_id):
    """支付租金（从钱包扣款）"""
    from app.models import Wallet
    from decimal import Decimal
    
    payment = Payment.query.get_or_404(payment_id)
    contract = Contract.query.get(payment.contract_id)

    if not contract or current_user.id != contract.tenant_id:
        return jsonify({'error': '只有租客才能支付租金'}), 403

    # 只有生效中的合同才能支付
    if contract.status != 'active':
        return jsonify({'error': f'该合同已{contract.status}，无法支付'}), 409

    if payment.status == 'paid':
        return jsonify({'error': '该账单已支付'}), 409

    # 获取或创建用户钱包
    user_wallet = current_user.wallet
    if not user_wallet:
        user_wallet = Wallet(
            user_id=current_user.id,
            balance=Decimal('0'),
            total_recharge=Decimal('0'),
            total_withdraw=Decimal('0'),
            total_spent=Decimal('0'),
        )
        db.session.add(user_wallet)
        db.session.flush()
    
    # 检查钱包余额
    amount = Decimal(str(payment.amount))
    if user_wallet.balance < amount:
        return jsonify({
            'error': f'钱包余额不足',
            'required': float(amount),
            'balance': float(user_wallet.balance),
            'shortage': float(amount - user_wallet.balance)
        }), 409
    
    # 从钱包扣款
    from app.models import WalletTransaction
    balance_before = user_wallet.balance
    user_wallet.balance -= amount
    user_wallet.total_spent += amount
    user_wallet.updated_at = datetime.now()
    
    # 创建交易记录
    transaction = WalletTransaction(
        wallet_id=user_wallet.id,
        transaction_type='payment',
        amount=amount,
        balance_before=balance_before,
        balance_after=user_wallet.balance,
        related_id=payment.id,
        related_type='payment',
        status='completed',
        description=f'支付合同 #{contract.public_id} 的租金',
        completed_at=datetime.now()
    )
    
    # 更新支付记录
    payment.status = 'paid'
    payment.payment_date = datetime.now()
    
    db.session.add(transaction)
    db.session.commit()

    return jsonify({
        'message': '租金支付成功',
        'payment': _serialize_payment(payment),
        'wallet_balance': float(user_wallet.balance),
    }), 200


@payments.route('/<int:payment_id>/overdue', methods=['PUT'])
@login_required
def mark_overdue(payment_id):
    """标记账单为逾期（房东/管理员操作）"""
    payment = Payment.query.get_or_404(payment_id)
    contract = Contract.query.get(payment.contract_id)

    if not contract or (current_user.id != contract.landlord_id and current_user.role != 'admin'):
        return jsonify({'error': '只有房东或管理员才能标记逾期'}), 403

    # 只有生效中的合同才能记录逾期
    if contract.status != 'active':
        return jsonify({'error': f'该合同已{contract.status}，无法标记'}), 409

    if payment.status in ['paid', 'overdue']:
        return jsonify({'error': f'该账单状态为 {payment.status}，无法标记逾期'}), 409

    payment.status = 'overdue'
    db.session.commit()

    return jsonify({
        'message': '已标记为逾期',
        'payment': _serialize_payment(payment),
    }), 200
