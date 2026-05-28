# Generated manually - import historical likes/favorites/comments into Notification table

from django.db import migrations


def forwards_func(apps, schema_editor):
    Notification = apps.get_model('app01', 'Notification')
    PostLike = apps.get_model('app01', 'PostLike')
    PostFavorite = apps.get_model('app01', 'PostFavorite')
    Comment = apps.get_model('app01', 'Comment')

    notifications_to_create = []

    # 1. 导入历史点赞记录（排除自己给自己的帖子点赞）
    for like in PostLike.objects.select_related('user', 'post__author').all():
        if like.user_id == like.post.author_id:
            continue
        notifications_to_create.append(Notification(
            recipient_id=like.post.author_id,
            actor_id=like.user_id,
            post_id=like.post_id,
            notification_type='like',
            is_read=True,
            created_at=like.create_time,
        ))

    # 2. 导入历史收藏记录
    for fav in PostFavorite.objects.select_related('user', 'post__author').all():
        if fav.user_id == fav.post.author_id:
            continue
        notifications_to_create.append(Notification(
            recipient_id=fav.post.author_id,
            actor_id=fav.user_id,
            post_id=fav.post_id,
            notification_type='favorite',
            is_read=True,
            created_at=fav.created_at,
        ))

    # 3. 导入历史评论记录
    for comment in Comment.objects.select_related('user', 'post__author').all():
        if comment.user_id == comment.post.author_id:
            continue
        notifications_to_create.append(Notification(
            recipient_id=comment.post.author_id,
            actor_id=comment.user_id,
            post_id=comment.post_id,
            notification_type='comment',
            is_read=True,
            created_at=comment.create_time,
        ))

    # 批量创建，忽略重复（unique_together on recipient+actor+post+type 不存在所以用 bulk_create）
    if notifications_to_create:
        Notification.objects.bulk_create(notifications_to_create, batch_size=500)


class Migration(migrations.Migration):

    dependencies = [
        ('app01', '0047_notification'),
    ]

    operations = [
        migrations.RunPython(forwards_func, migrations.RunPython.noop),
    ]
