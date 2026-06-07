from app01 import models


def unread_notification_count(request):
    """全局上下文处理器 - 未读通知数量"""
    unread_count = 0
    if request.session.get('info'):
        user_id = request.session['info']['id']
        unread_count = models.Notification.objects.filter(
            recipient_id=user_id, is_read=False
        ).count()
    return {'unread_count': unread_count}
