# 4. 在urls.py中添加账户设置路由
from django.contrib import admin
from django.urls import path
from app01 import views
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include

urlpatterns = [
    #    path("admin/", admin.site.urls),

    path("", views.index),

    # 登录
    path("login/", views.login),

    # 验证码
    path("image/code/", views.image_code),

    # 登出
    path("logout/", views.logout),

    # 主页
    path("home/", views.home),

    # 用户列表
    path("user/list/", views.user_list),

    # 个人资料
    path("personal/<int:nid>/", views.personal),

    # 添加用户
    path("user/add/", views.user_add),

    # 更改用户信息
    path("user/<int:nid>/edit/", views.user_edit),

    # 删除用户
    path("user/<int:nid>/delete/", views.user_delete),

    # 新建帖子
    # path("post/add/", views.post_add),
    path('plate/<int:nid>/post/add/', views.post_add, name='post_add'),

    # 帖子详情
    path('post/<int:nid>/details/', views.post_details),

    # 添加点赞URL
    path('post/<int:nid>/like/', views.post_like, name='post_like'),

    # 更改帖子
    path("post/<int:nid>/edit/", views.post_edit),

    # 详情页删除帖子
    path("post/<int:nid>/delete1/", views.post_delete1),

    # 个人中心删除帖子
    path("post/<int:nid>/delete2/", views.post_delete2),

    # 板块
    path("plate/<int:nid>/", views.plate),

    # 板块列表
    path('plate/list/', views.plate_list, name='plate_list'),

    # 添加板块
    path('plate/add/', views.plate_add, name='plate_add'),

    # 编辑板块
    path('plate/<int:nid>/edit/', views.plate_edit, name='plate_edit'),

    # 删除板块
    path('plate/<int:nid>/delete/', views.plate_delete, name='plate_delete'),

    # 评论
    path('comment/<int:nid>/add/', views.comment_add, name='add_comment'),

    # 删除评论
    path('comment/<int:nid>/delete/', views.comment_delete),

    # 资讯列表
    path('information/', views.information_list, name='information_list'),

    # 账户设置
    path('user/settings/', views.user_settings, name='user_settings'),

    # 评分系统相关URL - 改为基于Game模型
    path('rate/game/<int:game_id>/', views.rate_game, name='rate_game'),
    path('game/<int:game_id>/rating-info/', views.get_game_rating_info, name='get_game_rating_info'),

    # 新增：游戏评分页面 - 修正URL名称，与layout.html中的链接一致
    path('ratings/', views.game_ratings, name='game_ratings'),
    path('ratings/<int:game_id>/', views.game_rating_detail, name='game_rating_detail'),

    # 游戏编辑和删除
    path('game/<int:game_id>/edit/', views.game_edit, name='game_edit'),
    path('game/<int:game_id>/delete/', views.game_delete, name='game_delete'),

    # 添加游戏
    path('game/add/', views.game_add, name='game_add'),

    # 修改密码
    path('user/<int:nid>/change_password/', views.change_password),

    # 用户搜索
    path('user/search/', views.user_search, name='user_search'),

    # 关注功能
    path('user/follow/', views.follow_user, name='follow_user'),
    path('user/<int:user_id>/followers/', views.followers_list, name='followers_list'),
    path('user/<int:user_id>/following/', views.following_list, name='following_list'),

    # 收藏功能
    path('post/<int:nid>/favorite/', views.post_favorite, name='post_favorite'),
    path('user/favorites/', views.favorites_list, name='favorites_list'),
    # 通知功能
    path('user/notifications/', views.notifications_list, name='notifications_list'),
    path('notification/read/', views.notification_read, name='notification_read'),
    path('notification/read/all/', views.notification_read_all, name='notification_read_all'),
    # AI 游戏助手
    path('ai/chat/', views.ai_chat_page, name='ai_chat'),
    path('ai/chat/api/', views.ai_chat_api, name='ai_chat_api'),
    path('ai/chat/history/', views.ai_chat_history, name='ai_chat_history'),
    path('ai/chat/delete-session/', views.ai_chat_delete_session, name='ai_chat_delete_session'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)