"""
钱包系统功能测试
测试钱包的充值、提现、支付流程
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from app.extensions import db
from app.models import User, Wallet, WalletTransaction, Contract, Payment
from decimal import Decimal
from datetime import datetime, timedelta

app = create_app('development')

def test_wallet_creation():
    """测试钱包自动创建"""
    print("\n=== 测试 1: 钱包自动创建 ===")
    
    with app.app_context():
        # 查找一个租客
        tenant = User.query.filter_by(role='tenant').first()
        if not tenant:
            print("❌ 没有找到租客，跳过测试")
            return False
        
        print(f"租客: {tenant.username} (ID: {tenant.id})")
        
        # 检查或创建钱包
        if not tenant.wallet:
            wallet = Wallet(
                user_id=tenant.id,
                balance=Decimal('0'),
                total_recharge=Decimal('0'),
                total_withdraw=Decimal('0'),
                total_spent=Decimal('0'),
            )
            db.session.add(wallet)
            db.session.commit()
            print(f"✅ 创建新钱包 (ID: {wallet.id})")
        else:
            print(f"✅ 找到现有钱包 (ID: {tenant.wallet.id}), 余额: ¥{tenant.wallet.balance}")
        
        return True


def test_wallet_recharge():
    """测试钱包充值"""
    print("\n=== 测试 2: 钱包充值 ===")
    
    with app.app_context():
        tenant = User.query.filter_by(role='tenant').first()
        if not tenant:
            print("❌ 没有找到租客")
            return False
        
        wallet = tenant.wallet
        if not wallet:
            wallet = Wallet(
                user_id=tenant.id,
                balance=Decimal('0'),
                total_recharge=Decimal('0'),
                total_withdraw=Decimal('0'),
                total_spent=Decimal('0'),
            )
            db.session.add(wallet)
            db.session.flush()
            print(f"✅ 创建钱包 (ID: {wallet.id})")
        
        # 刷新session确保关系正确
        db.session.refresh(tenant)
        wallet = Wallet.query.get(wallet.id)
        if not wallet:
            print("❌ 无法获取钱包")
            return False
        
        # 执行充值
        recharge_amount = Decimal('100.00')
        balance_before = wallet.balance
        
        wallet.balance += recharge_amount
        wallet.total_recharge += recharge_amount
        
        transaction = WalletTransaction(
            wallet_id=wallet.id,
            transaction_type='recharge',
            amount=recharge_amount,
            balance_before=balance_before,
            balance_after=wallet.balance,
            status='completed',
            description='充值 ¥100.00',
            completed_at=datetime.utcnow()
        )
        
        db.session.add(transaction)
        db.session.commit()
        
        print(f"✅ 充值 ¥{recharge_amount}")
        print(f"   充值前余额: ¥{balance_before}")
        print(f"   充值后余额: ¥{wallet.balance}")
        print(f"   交易ID: {transaction.id}")
        
        return True


def test_wallet_payment():
    """测试钱包支付"""
    print("\n=== 测试 3: 钱包支付租金 ===")
    
    with app.app_context():
        tenant = User.query.filter_by(role='tenant').first()
        if not tenant:
            print("❌ 没有找到租客")
            return False
        
        # 查找租客的合同和账单
        contract = Contract.query.filter_by(tenant_id=tenant.id).first()
        if not contract:
            print("❌ 没有找到租客的合同")
            return False
        
        payment = Payment.query.filter_by(contract_id=contract.id, status='unpaid').first()
        if not payment:
            print("❌ 没有找到未支付的账单")
            return False
        
        wallet = tenant.wallet
        if not wallet:
            print("❌ 租客没有钱包")
            return False
        
        payment_amount = Decimal(str(payment.amount))
        
        # 检查余额
        if wallet.balance < payment_amount:
            print(f"❌ 钱包余额不足 (需要: ¥{payment_amount}, 实际: ¥{wallet.balance})")
            return False
        
        # 执行支付
        balance_before = wallet.balance
        wallet.balance -= payment_amount
        wallet.total_spent += payment_amount
        
        transaction = WalletTransaction(
            wallet_id=wallet.id,
            transaction_type='payment',
            amount=payment_amount,
            balance_before=balance_before,
            balance_after=wallet.balance,
            related_id=payment.id,
            related_type='payment',
            status='completed',
            description=f'支付合同 #{contract.public_id} 的租金',
            completed_at=datetime.utcnow()
        )
        
        payment.status = 'paid'
        payment.payment_date = datetime.utcnow()
        
        db.session.add(transaction)
        db.session.commit()
        
        print(f"✅ 支付账单 (ID: {payment.id})")
        print(f"   支付金额: ¥{payment_amount}")
        print(f"   支付前余额: ¥{balance_before}")
        print(f"   支付后余额: ¥{wallet.balance}")
        print(f"   账单状态: {payment.status}")
        print(f"   交易ID: {transaction.id}")
        
        return True


def test_wallet_transactions():
    """测试查询交易记录"""
    print("\n=== 测试 4: 查询交易记录 ===")
    
    with app.app_context():
        tenant = User.query.filter_by(role='tenant').first()
        if not tenant or not tenant.wallet:
            print("❌ 没有找到租客或钱包")
            return False
        
        wallet = tenant.wallet
        transactions = WalletTransaction.query.filter_by(wallet_id=wallet.id).order_by(
            WalletTransaction.created_at.desc()
        ).limit(5).all()
        
        if not transactions:
            print("⚠️ 没有找到交易记录")
            return True
        
        print(f"✅ 找到 {len(transactions)} 条交易记录")
        for txn in transactions:
            type_name = {
                'recharge': '充值',
                'withdraw': '提现',
                'payment': '支付',
                'refund': '退款',
            }.get(txn.transaction_type, txn.transaction_type)
            
            print(f"   {type_name}: {txn.amount:>8} | 余额: {txn.balance_after:>8} | {txn.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        
        return True


def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print(" 🧪 平台钱包系统 - 功能测试")
    print("="*60)
    
    results = []
    
    results.append(("钱包创建", test_wallet_creation()))
    results.append(("钱包充值", test_wallet_recharge()))
    results.append(("钱包支付", test_wallet_payment()))
    results.append(("交易记录", test_wallet_transactions()))
    
    print("\n" + "="*60)
    print(" 📊 测试结果摘要")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status} | {name}")
    
    print("-"*60)
    print(f"总计: {passed}/{total} 通过")
    print("="*60 + "\n")
    
    return passed == total


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
