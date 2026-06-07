# 1. 更新models.py中的模型关系，确保级联删除
from django.db import models
from django.conf import settings
from decimal import Decimal
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.core.validators import MinValueValidator, MaxValueValidator, MinLengthValidator, MaxLengthValidator


class UserInfo(models.Model):
    '''用户模型'''
    id = models.BigIntegerField(primary_key=True, editable=False)
    name = models.CharField(verbose_name='用户名', max_length=16)
    password = models.CharField(
        verbose_name='密码',
        max_length=32,
        validators=[
            MinLengthValidator(8, message='密码长度不能少于8位'),
            MaxLengthValidator(16, message='密码长度不能超过16位')
        ]
    )
    age = models.IntegerField(verbose_name='年龄')
    create_time = models.DateField(verbose_name='创建时间', auto_now_add=True)
    signature = models.TextField(verbose_name='个性签名', max_length=150, null=True, blank=True)  # 添加长度限制
    gender_choices = (
        (1, "男"),
        (2, "女")
    )
    gender = models.SmallIntegerField(verbose_name='性别', choices=gender_choices, default=1)
    admin_choices = (
        (1, "否"),
        (2, "是")
    )
    is_admin = models.SmallIntegerField(verbose_name='是否为管理员', choices=admin_choices, default=1)
    avatar = models.ImageField(
        verbose_name='头像',
        upload_to='avatars/',
        null=True,
        blank=True,
        max_length=64,
        default='../static/img/default.png'
    )

    def __str__(self):
        return self.name

# 设置起始ID
START_ID = 10000001

@receiver(pre_save, sender=UserInfo)
def set_user_id(sender, instance, **kwargs):
    if not instance.id:  # 新创建对象
        # 获取当前最大ID
        last_id = UserInfo.objects.order_by('-id').values_list('id', flat=True).first()
        instance.id = last_id + 1 if last_id else START_ID

class GameType(models.Model):
    type = models.CharField(verbose_name='游戏类型', max_length=64)

    def __str__(self):
        return self.type


# 新增：游戏模型
class Game(models.Model):
    '''游戏模型'''
    name = models.CharField(verbose_name='游戏名称', max_length=64)  # 增加长度
    description = models.TextField(verbose_name='游戏描述', max_length=1000)  # 添加长度限制
    image = models.ImageField(
        verbose_name='游戏封面',
        upload_to='game_images/',
        null=True,
        blank=True,
        max_length=64
    )
    developer = models.CharField(verbose_name='开发商', max_length=64, null=True, blank=True)  # 增加长度
    release_date = models.DateField(verbose_name='发行日期', null=True, blank=True)
    type = models.ForeignKey(
        verbose_name='游戏类型',
        to='GameType',
        to_field='id',
        on_delete=models.CASCADE,
        default=1
    )
    # 平均评分
    avg_rating = models.DecimalField(
        verbose_name='平均评分',
        max_digits=3,
        decimal_places=1,
        default=Decimal('0.0'),
        validators=[MinValueValidator(Decimal('0.0')), MaxValueValidator(Decimal('10.0'))]
    )
    # 评分人数
    rating_count = models.PositiveIntegerField(verbose_name='评分人数', default=0)

    def __str__(self):
        return self.name


class Plate(models.Model):
    '''板块模型'''
    name = models.CharField(verbose_name='板块', max_length=64)  # 增加长度
    # 注意：我们不会在这里直接添加description字段，
    # 而是通过迁移文件安全地添加，以避免与现有数据库冲突
    image = models.ImageField(verbose_name='板块图片', upload_to='plate_images/', null=True, blank=True,max_length=64)
    image1 = models.ImageField(verbose_name='板块图片1', upload_to='plate_images/', null=True, blank=True,max_length=64)
    image2 = models.ImageField(verbose_name='板块图片2', upload_to='plate_images/', null=True, blank=True,max_length=64)
    image3 = models.ImageField(verbose_name='板块图片3', upload_to='plate_images/', null=True, blank=True,max_length=64)
    type = models.ForeignKey(verbose_name='类型', to='GameType', to_field='id', on_delete=models.CASCADE, default=1)

    def __str__(self):
        return self.name


class PostType(models.Model):
    type = models.CharField(verbose_name='帖子类型', max_length=64)

    def __str__(self):
        return self.type


class Post(models.Model):
    '''帖子模型'''
    title = models.CharField(verbose_name='标题', max_length=128)  # 增加长度
    author = models.ForeignKey(verbose_name='作者', to='UserInfo', to_field='id', on_delete=models.CASCADE, default=1)
    datetime = models.DateTimeField(auto_now_add=True, verbose_name="发布时间")
    text = models.TextField(verbose_name='正文', max_length=5000)  # 添加长度限制
    plate = models.ForeignKey(verbose_name='板块', to='Plate', to_field='id', on_delete=models.CASCADE, default=1)
    type = models.ForeignKey(verbose_name='类型', to='PostType', to_field='id', on_delete=models.CASCADE, default=1)


class Comment(models.Model):
    '''评论模型'''
    text = models.TextField(verbose_name='评论', max_length=1000)  # 添加长度限制
    create_time = models.DateTimeField(verbose_name='评论时间', auto_now_add=True)
    user = models.ForeignKey(verbose_name='用户', to='UserInfo', to_field='id', on_delete=models.CASCADE, default=1)
    post = models.ForeignKey(verbose_name='帖子', to='Post', to_field='id', on_delete=models.CASCADE, default=1)


class PostLike(models.Model):
    """帖子点赞模型"""
    user = models.ForeignKey(verbose_name='点赞用户', to='UserInfo', on_delete=models.CASCADE,
                             related_name='post_likes')
    post = models.ForeignKey(verbose_name='被点赞帖子', to='Post', on_delete=models.CASCADE, related_name='likes', )
    create_time = models.DateTimeField(auto_now_add=True, verbose_name='点赞时间')

    class Meta:
        verbose_name = '帖子点赞'
        verbose_name_plural = verbose_name
        unique_together = ('user', 'post')


class PostFavorite(models.Model):
    """帖子收藏模型"""
    user = models.ForeignKey(verbose_name='收藏用户', to='UserInfo', on_delete=models.CASCADE,
                             related_name='post_favorites')
    post = models.ForeignKey(verbose_name='被收藏帖子', to='Post', on_delete=models.CASCADE, related_name='favorites')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='收藏时间')

    class Meta:
        verbose_name = '帖子收藏'
        verbose_name_plural = verbose_name
        unique_together = ('user', 'post')



class Notification(models.Model):
    """通知消息模型"""
    NOTIFICATION_TYPES = (
        ('like', '点赞'),
        ('favorite', '收藏'),
        ('comment', '评论'),
    )

    recipient = models.ForeignKey(UserInfo, on_delete=models.CASCADE, related_name='notifications',
                                 verbose_name='接收者')
    actor = models.ForeignKey(UserInfo, on_delete=models.CASCADE, related_name='sent_notifications',
                              verbose_name='触发者')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='notifications',
                             verbose_name='相关帖子')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES,
                                         verbose_name='通知类型')
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '通知'
        verbose_name_plural = verbose_name
        ordering = ['-created_at']


class AIChatRecord(models.Model):
    """AI 聊天记录模型"""
    ROLE_CHOICES = (('user', '用户'), ('assistant', '助手'))

    user = models.ForeignKey(UserInfo, on_delete=models.CASCADE, related_name='ai_chats',
                             verbose_name='用户')
    session_id = models.CharField(max_length=64, db_index=True, verbose_name='会话ID')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, verbose_name='角色')
    content = models.TextField(verbose_name='消息内容')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = 'AI聊天记录'
        verbose_name_plural = verbose_name
        ordering = ['created_at']
        index_together = [['user', 'session_id']]


# 修改：游戏评分模型 - 改为关联Game模型
class GameRating(models.Model):
    user = models.ForeignKey(UserInfo, on_delete=models.CASCADE)
    game = models.ForeignKey(Game, on_delete=models.CASCADE)
    rating = models.DecimalField(
        verbose_name='评分',
        max_digits=3,
        decimal_places=1,
        validators=[MinValueValidator(Decimal('0.0')), MaxValueValidator(Decimal('10.0'))]
    )
    comment = models.TextField(verbose_name='评价', max_length=1000, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'game')

    def __str__(self):
        return f"{self.user.name} 对 {self.game.name} 评分: {self.rating}分"


class UserFollow(models.Model):
    """用户关注模型"""
    follower = models.ForeignKey(UserInfo, on_delete=models.CASCADE, related_name='following', verbose_name='关注者')
    followed = models.ForeignKey(UserInfo, on_delete=models.CASCADE, related_name='followers', verbose_name='被关注者')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='关注时间')

    class Meta:
        unique_together = ('follower', 'followed')
        verbose_name = '用户关注'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.follower.name} 关注了 {self.followed.name}"