"""
通知服务模块
用于创建、管理和查询用户通知
"""
from datetime import datetime
from app.extensions import db
from app.models import Notification, User


class NotificationService:
    """通知服务类"""
    
    @staticmethod
    def create_notification(
        recipient_id: int,
        notification_type: str,
        title: str,
        message: str,
        sender_id: int = None,
        related_id: int = None,
        related_type: str = None
    ):
        """
        创建通知
        
        Args:
            recipient_id: 接收者ID
            notification_type: 通知类型
            title: 通知标题
            message: 通知消息
            sender_id: 发送者ID（可选）
            related_id: 相关对象ID（可选）
            related_type: 相关对象类型（可选）
            
        Returns:
            Notification: 创建的通知对象
        """
        notification = Notification(
            recipient_id=recipient_id,
            sender_id=sender_id,
            notification_type=notification_type,
            title=title,
            message=message,
            related_id=related_id,
            related_type=related_type
        )
        db.session.add(notification)
        try:
            db.session.commit()
            return notification
        except Exception as e:
            db.session.rollback()
            print(f"创建通知失败: {e}")
            return None
    
    @staticmethod
    def get_user_notifications(user_id: int, unread_only: bool = False, limit: int = None):
        """
        获取用户的通知列表
        
        Args:
            user_id: 用户ID
            unread_only: 只获取未读通知
            limit: 限制数量
            
        Returns:
            list: 通知对象列表
        """
        query = Notification.query.filter_by(recipient_id=user_id)
        
        if unread_only:
            query = query.filter_by(is_read=False)
        
        query = query.order_by(Notification.created_at.desc())
        
        if limit:
            query = query.limit(limit)
        
        return query.all()
    
    @staticmethod
    def get_unread_count(user_id: int):
        """获取用户的未读通知数"""
        return Notification.query.filter_by(
            recipient_id=user_id,
            is_read=False
        ).count()
    
    @staticmethod
    def mark_as_read(notification_id: int):
        """标记通知为已读"""
        notification = Notification.query.get(notification_id)
        if notification:
            notification.is_read = True
            db.session.commit()
            return True
        return False
    
    @staticmethod
    def mark_all_as_read(user_id: int):
        """标记用户的所有通知为已读"""
        Notification.query.filter_by(
            recipient_id=user_id,
            is_read=False
        ).update({'is_read': True})
        db.session.commit()
    
    @staticmethod
    def delete_notification(notification_id: int):
        """删除通知"""
        notification = Notification.query.get(notification_id)
        if notification:
            db.session.delete(notification)
            db.session.commit()
            return True
        return False
    
    @staticmethod
    def delete_all_notifications(user_id: int):
        """删除用户的所有通知"""
        Notification.query.filter_by(recipient_id=user_id).delete()
        db.session.commit()


# 快捷函数 - 预约相关通知
def notify_appointment_requested(appointment_id: int, landlord_id: int, tenant_id: int, tenant_name: str):
    """通知房东有新的预约请求"""
    return NotificationService.create_notification(
        recipient_id=landlord_id,
        sender_id=tenant_id,
        notification_type='appointment_request',
        title='新的预约请求',
        message=f'{tenant_name} 请求预约看房。',
        related_id=appointment_id,
        related_type='Appointment'
    )


def notify_appointment_confirmed(appointment_id: int, tenant_id: int):
    """通知租客预约已确认"""
    return NotificationService.create_notification(
        recipient_id=tenant_id,
        notification_type='appointment_confirmed',
        title='预约已确认',
        message='您的预约已被房东确认。',
        related_id=appointment_id,
        related_type='Appointment'
    )


def notify_appointment_cancelled(appointment_id: int, tenant_id: int):
    """通知租客预约已取消"""
    return NotificationService.create_notification(
        recipient_id=tenant_id,
        notification_type='appointment_cancelled',
        title='预约已取消',
        message='您的预约已被房东取消。',
        related_id=appointment_id,
        related_type='Appointment'
    )


# 快捷函数 - 评价/评论相关通知
def notify_review_posted(review_id: int, landlord_id: int, tenant_name: str):
    """通知房东收到了新的评价"""
    return NotificationService.create_notification(
        recipient_id=landlord_id,
        notification_type='review_posted',
        title='收到新的房源评价',
        message=f'{tenant_name} 对您的房源进行了评价。',
        related_id=review_id,
        related_type='Review'
    )


def notify_comment_replied(post_id: int, recipient_id: int, commenter_name: str):
    """通知用户收到了对社区评论的回复"""
    return NotificationService.create_notification(
        recipient_id=recipient_id,
        notification_type='comment_reply',
        title='您的评论收到了新的回复',
        message=f'{commenter_name} 回复了您的评论。',
        related_id=post_id,
        related_type='Post'
    )


# 快捷函数 - 合同相关通知
def notify_contract_created(contract_id: int, tenant_id: int, landlord_id: int):
    """通知租客和房东合同已创建"""
    NotificationService.create_notification(
        recipient_id=tenant_id,
        notification_type='contract_created',
        title='租赁合同已创建',
        message='您的租赁合同已创建，请查看详情。',
        related_id=contract_id,
        related_type='Contract'
    )
    return NotificationService.create_notification(
        recipient_id=landlord_id,
        notification_type='contract_created',
        title='租赁合同已创建',
        message='新的租赁合同已创建，请查看详情。',
        related_id=contract_id,
        related_type='Contract'
    )


def notify_payment_due(payment_id: int, tenant_id: int, due_date: str):
    """通知租客租金到期"""
    return NotificationService.create_notification(
        recipient_id=tenant_id,
        notification_type='payment_due',
        title='租金支付提醒',
        message=f'您的租金将在 {due_date} 到期，请及时支付。',
        related_id=payment_id,
        related_type='Payment'
    )


# 快捷函数 - 系统通知
def notify_system_message(recipient_id: int, title: str, message: str):
    """发送系统通知"""
    return NotificationService.create_notification(
        recipient_id=recipient_id,
        notification_type='system_notice',
        title=title,
        message=message
    )
