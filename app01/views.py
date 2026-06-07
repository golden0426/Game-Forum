# 1. 更新views.py中的home函数，添加推荐游戏数据
from django.shortcuts import render, redirect, HttpResponse, get_object_or_404
from django import forms
from app01.utils.form import PostModelForm, UserModelForm, PlateModelForm, GameModelForm, UserEditModelForm,PasswordChangeForm
from app01.utils.bootstrap import BootStrapForm
from app01 import models
from app01.utils.code import check_code
from app01.utils.pagination import Pagination
from app01.models import Plate, UserInfo, Game
from django.http import JsonResponse
from datetime import datetime, date, time
from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models import Avg, Count, OuterRef, Subquery
from decimal import Decimal
from django.db.models import Count, F
from django.views.decorators.csrf import csrf_exempt

class LoginForm(BootStrapForm):  # 用Form和ModelForm差别不大
    '''form'''
    name = forms.CharField(label='用户名', widget=forms.TextInput)
    password = forms.CharField(label='密码', widget=forms.PasswordInput)
    code = forms.CharField(label='验证码', widget=forms.TextInput)


def index(request):
    return render(request, "layout.html")


def login(request):
    '''登录'''
    if request.method == 'GET':
        form = LoginForm
        return render(request, 'login.html', {'form': form})

    form = LoginForm(data=request.POST)
    if form.is_valid():
        # 获取记住密码选项的值（None或'on'）
        remember_me = request.POST.get('remember')

        user_input_code = form.cleaned_data.pop('code')
        code = request.session.get('image_code', '')
        if code.upper() != user_input_code.upper():
            form.add_error('code', '验证码错误')
            return render(request, 'login.html', {'form': form})

        user_object = models.UserInfo.objects.filter(**form.cleaned_data).first()  # 去获取用户名和密码与用户输入的信息一致的数据
        if not user_object:  # 检验是否有这个数据
            form.add_error('password', '用户名或密码错误')
            return render(request, 'login.html', {'form': form})
        if user_object:
            request.session['info'] = {'id': user_object.id, 'username': user_object.name}

        if user_object.is_admin == 2:  # 判断是否是管理员
            request.session['admin'] = {'id': user_object.id, 'username': user_object.name}

        # 根据是否勾选记住密码设置有效期
        if remember_me:
            # 记住密码，设置7天有效期
            request.session.set_expiry(60 * 60 * 24 * 7)
        else:
            # 不记住密码，关闭浏览器后失效
            request.session.set_expiry(0)
        return redirect('/home/')
    else:
        return render(request, 'login.html', {'form': form})


from io import BytesIO  # BytesIO用于在内存中创建二进制数据流，相当于一个内存中的 "文件"


def image_code(request):
    '''生成图片验证码'''

    # 调用pillow函数,生成图片
    img, code_string = check_code()
    print(code_string)

    # 写入到自己的session中，以便于后续获取验证码再进行校验
    request.session['image_code'] = code_string
    # 给session设置60s超时
    request.session.set_expiry(60)

    stream = BytesIO()  # 创建一个BytesIO对象，作为内存中的二进制数据流缓冲区
    img.save(stream, 'png')  # 将图片对象img保存到内存缓冲区stream，第二个参数指定图片格式为 PNG
    return HttpResponse(stream.getvalue())


def logout(request):
    '''退出登录'''
    request.session.clear()
    return redirect('/login/')


def home(request):
    '''主页'''
    data_dict = {}
    search_data = request.GET.get('q', '')

    # 获取类型筛选参数
    type_id = request.GET.get('type_id', '')
    if type_id:
        data_dict['type_id'] = type_id

    if search_data:  # 检查变量 search_data 是否为 "真值"
        data_dict["title__contains"] = search_data

    # 使用annotate计算每个帖子的评论数量
    from django.db.models import Count, F
    queryset = models.Post.objects.filter(**data_dict).annotate(comment_count=Count('comment')).order_by('-datetime')

    page_object = Pagination(request, queryset)

    # 为三个固定类别获取板块（按帖子数排序，取前10）
    fixed_categories = ['手游', '网游', '单机']
    category_boards = {}
    for cat_name in fixed_categories:
        # 根据GameType查找对应的板块
        try:
            gametype = models.GameType.objects.get(type=cat_name)
            boards = models.Plate.objects.filter(type=gametype).annotate(
                post_count=Count('post')
            ).order_by('-post_count')[:10]
            category_boards[cat_name] = boards
        except models.GameType.DoesNotExist:
            # 如果类别不存在，返回空列表
            category_boards[cat_name] = []

    # 获取热门板块（前6个）
    all_plates = models.Plate.objects.annotate(post_count=Count('post')).order_by('-post_count')
    hot_plates = all_plates[:6]

    all_gametype = models.PostType.objects.all()
    information = models.Post.objects.filter(type_id=3).order_by('-datetime')[:7]
    activity = models.Post.objects.filter(type_id=4).order_by('-datetime')[:7]

    # 获取推荐游戏（按评分高低排序，显示前5个）
    recommended_games = models.Game.objects.filter(
        avg_rating__gt=0  # 只显示有评分的游戏
    ).order_by('-avg_rating')[:5]

    context = {
        'queryset': page_object.queryset,
        'page_string': page_object.html(),
        'hot_plates': hot_plates,
        'all_plates': all_plates,  # 传递所有板块数据
        'search_data': search_data,
        'all_gametype': all_gametype,
        'information': information,
        'activity': activity,
        'fixed_category_boards': category_boards,  # 传递固定类别的板块数据
        'current_type_id': type_id,  # 传递当前类型ID用于高亮
        'recommended_games': recommended_games,  # 传递推荐游戏数据
    }
    return render(request, 'home.html', context)


def post_add(request, nid):  # 接收板块ID参数
    """发帖视图"""
    if request.method == "GET":
        form = PostModelForm()
        return render(request, 'post_add.html', {
            'form': form,
            'nid': nid,
        })

    # 处理POST请求
    form = PostModelForm(data=request.POST)
    if form.is_valid():
        # 关键：从URL参数获取板块ID并设置
        if nid:
            # 保存前先关联板块
            form.instance.plate_id = nid
            # 设置作者
            form.instance.author_id = request.session.get('info')['id']
            form.save()
            # 重定向到当前板块页面
            return redirect(f'/plate/{nid}/')

    return render(request, 'post_add.html', {'form': form})


def post_delete1(request, nid):
    '''详情页删除帖子'''
    post = models.Post.objects.filter(id=nid).first()
    if post:
        # 获取帖子作者ID（确保只能只能删除自己的帖子）
        author_id = post.author_id
        # 执行删除操作
        post.delete()
        # 重定向到该作者的个人中心
        return redirect('/home/')

        # 如果帖子不存在，默认重定向到首页（或其他容错页面）
    return redirect('/home/')


def post_delete2(request, nid):
    '''个人中心删除帖子'''
    post = models.Post.objects.filter(id=nid).first()
    if post:
        # 获取帖子作者ID（确保只能只能删除自己的帖子）
        author_id = post.author_id
        # 执行删除操作
        post.delete()
        # 重定向到该作者的个人中心
        return redirect(f'/personal/{author_id}/')

        # 如果帖子不存在，默认重定向到首页（或其他容错页面）
    return redirect('/home/')


def post_edit(request, nid):
    '''编辑帖子'''
    row_object = models.Post.objects.filter(id=nid).first()
    if request.method == 'GET':
        form = PostModelForm(instance=row_object)
        return render(request, 'post_edit.html', {'form': form, 'nid': nid})
    form = PostModelForm(data=request.POST, instance=row_object)
    if form.is_valid():
        form.save()
        return redirect(f'/post/{nid}/details/')
    else:
        return render(request, 'post_edit.html', {'form': form})


def post_details(request, nid):
    '''帖子详情'''
    queryset = models.Post.objects.filter(id=nid).first()
    all_plates = Plate.objects.all()
    comments = models.Comment.objects.filter(post_id=nid).order_by('-create_time')
    # 统计评论数量
    comment_count = comments.count()

    # 检查当前用户是否已点赞
    user_liked = False
    if request.session.get('info'):
        user_id = request.session['info']['id']
        user_liked = models.PostLike.objects.filter(user_id=user_id, post=queryset).exists()

    # 检查当前用户是否已收藏
    user_favorited = False
    if request.session.get('info'):
        user_id = request.session['info']['id']
        user_favorited = models.PostFavorite.objects.filter(user_id=user_id, post=queryset).exists()

    context = {
        'queryset': queryset,
        'all_plates': all_plates,
        'comment': comments,
        'comment_count': comment_count,
        'user_liked': user_liked,
        'user_favorited': user_favorited
    }
    return render(request, 'post_details.html', context)


def post_like(request, nid):
    """帖子点赞功能"""
    if not request.session.get('info'):
        return JsonResponse({'status': False, 'msg': 'not_login'})

    user_id = request.session['info']['id']
    post = models.Post.objects.filter(id=nid).first()
    if not post:
        return JsonResponse({'status': False, 'msg': '帖子不存在'})

    try:
        # 检查是否已点赞
        like_obj = models.PostLike.objects.filter(user_id=user_id, post=post).first()
        if like_obj:
            # 取消点赞
            like_obj.delete()
            action = 'unlike'
        else:
            # 新增点赞
            models.PostLike.objects.create(user_id=user_id, post=post)
            if user_id != post.author_id:
                models.Notification.objects.create(
                    recipient_id=post.author_id,
                    actor_id=user_id,
                    post=post,
                    notification_type='like'
                )
            action = 'like'

        # 返回最新点赞数和操作
        return JsonResponse({
            'status': True,
            'action': action,
            'likes_count': post.likes.count()
        })
    except Exception as e:
        return JsonResponse({'status': False, 'msg': f'操作失败: {str(e)}'})


def comment_add(request, nid):
    '''发布评论'''
    comment = models.Comment.objects.filter(post_id=nid)
    if request.method == 'GET':
        return render(request, 'post_details.html', {'comment': comment})
    comment_text = request.POST.get('comment_text')
    if comment_text and request.session.get('info'):
        models.Comment.objects.create(
            text=comment_text,
            post_id=nid,
            user_id=request.session['info']['id'],
            create_time=datetime.now()  # 需要导入datetime模块
        )
        if request.session['info']['id'] != int(nid):
            comment_post = models.Post.objects.filter(id=nid).first()
            if comment_post and request.session['info']['id'] != comment_post.author_id:
                models.Notification.objects.create(
                    recipient_id=comment_post.author_id,
                    actor_id=request.session['info']['id'],
                    post=comment_post,
                    notification_type='comment'
                )
    # 无论提交成功与否，都重定向回帖子详情页
    return redirect(f'/post/{nid}/details/')


def comment_delete(request, nid):
    '''删除评论'''
    # 获取评论对象
    comment = get_object_or_404(models.Comment, id=nid)
    is_admin = request.session.get('admin') is not None
    # 验证权限（只有评论作者或管理员才能删除）
    if request.session.get('info') and comment.user.id == request.session['info'].get('id') or is_admin:
        # 保存关联的帖子ID，用于删除后跳转
        post_id = comment.post.id
        comment.delete()
        messages.success(request, "评论已成功删除")
        return redirect(f'/post/{post_id}/details')
    else:
        messages.error(request, "您没有权限删除这条评论")
        return redirect('/home/')


def user_list(request):
    '''用户列表'''
    info_dict = request.session.get('admin')  # 判断该用户是否有对应的session
    if not info_dict:
        return redirect('/login/')
    queryset = models.UserInfo.objects.all()
    page_object = Pagination(request, queryset)

    context = {
        'queryset': page_object.queryset,  # 分完页的数据
        'page_string': page_object.html(),  # 生成的页码
    }

    # 将参数传入模版
    return render(request, 'user_list.html', context)


def personal(request, nid):
    '''个人中心'''
    # 获取用户发布的帖子
    queryset = models.Post.objects.filter(author_id=nid).order_by('-datetime')

    user = models.UserInfo.objects.filter(id=nid).first()

    # 统计数据
    post_count = queryset.count()  # 帖子数量

    # 粉丝数和关注数
    followers_count = user.followers.count()
    following_count = user.following.count()

    # 获赞总数（用户所有帖子的点赞之和）
    from django.db.models import Count, Sum
    likes_agg = models.Post.objects.filter(author_id=nid).annotate(
        like_count=Count('likes')
    ).aggregate(total=Sum('like_count'))
    likes_count = likes_agg['total'] or 0

    # 当前登录用户是否已关注该用户
    is_following = False
    if request.session.get('info'):
        current_user_id = request.session['info']['id']
        is_following = models.UserFollow.objects.filter(
            follower_id=current_user_id, followed_id=nid
        ).exists()

    # 分页处理
    page_object = Pagination(request, queryset)

    # 收藏分页（仅查看自己主页时才查询）
    fav_queryset = None
    fav_page_string = None
    if request.session.get('info') and int(request.session['info']['id']) == nid:
        fav_qs = models.PostFavorite.objects.filter(user_id=nid).order_by('-created_at')
        fav_page_obj = Pagination(request, fav_qs)
        fav_queryset = fav_page_obj.queryset
        fav_page_string = fav_page_obj.html()

    # 获取用户注册时间
    user_info = models.UserInfo.objects.filter(id=nid).first()

    all_plates = Plate.objects.all()

    context = {
        'user': user,
        'queryset': page_object.queryset,
        'page_string': page_object.html(),
        'post_count': post_count,
        'user_info': user_info,
        'all_plates': all_plates,
        'followers_count': followers_count,
        'following_count': following_count,
        'likes_count': likes_count,
        'is_following': is_following,
        'favorites_count': user.post_favorites.count(),
        'fav_queryset': fav_queryset,
        'fav_page_string': fav_page_string,
    }
    return render(request, 'personal.html', context)


def user_add(request):
    '''添加用户（注册）'''
    if request.method == 'GET':
        form = UserModelForm()
        return render(request, 'user_add.html', {'form': form})

    form = UserModelForm(data=request.POST, files=request.FILES)
    if form.is_valid():
        # 检查是否有上传头像
        if 'avatar' in request.FILES:
            # 有上传头像，使用上传的头像
            form.save()
        else:
            # 没有上传头像，设置默认头像
            user = form.save(commit=False)  # 先不保存到数据库
            # 设置默认头像路径
            user.avatar = '../static/img/default.png'  # 默认头像路径
            user.save()  # 保存到数据库

        return render(request, 'register_success.html')
    else:
        return render(request, 'user_add.html', {'form': form})


def user_settings(request):
    """账户设置页面"""
    if not request.session.get('info'):
        return redirect('/login/')

    # 获取当前用户信息
    current_user_id = request.session['info']['id']
    user = models.UserInfo.objects.filter(id=current_user_id).first()

    context = {
        'title': '账户设置',
        'user': user,
    }
    return render(request, 'user_settings.html', context)


def user_edit(request, nid):
    """编辑用户信息"""
    if not request.session.get('info'):
        return redirect('/login/')

    # 检查用户是否有权限编辑此用户信息
    current_user_id = request.session['info']['id']
    if current_user_id != nid and not request.session.get('admin'):
        messages.error(request, "您没有权限编辑此用户信息")
        return redirect('/personal/' + str(current_user_id) + '/')

    user_object = models.UserInfo.objects.filter(id=nid).first()
    if not user_object:
        messages.error(request, "用户不存在")
        return redirect('/home/')

    if request.method == "GET":
        form = UserEditModelForm(instance=user_object)  # 使用编辑专用表单
        context = {
            "form": form,
            "title": "编辑用户信息",
        }
        return render(request, 'user_edit.html', context)

    form = UserEditModelForm(data=request.POST, files=request.FILES, instance=user_object)  # 使用编辑专用表单
    if form.is_valid():
        form.save()
        # 更新session中的用户信息
        request.session['info']['username'] = user_object.name
        messages.success(request, "用户信息更新成功")
        return redirect('/user/settings/')

    context = {
        "form": form,
        "title": "编辑用户信息",
    }
    return render(request, 'user_edit.html', context)


# 2. 更新views.py中的密码修改功能
def change_password(request, nid):
    """修改密码视图"""
    if not request.session.get('info'):
        return redirect('/login/')

    # 检查用户是否有权限修改此用户密码
    current_user_id = request.session['info']['id']
    if current_user_id != nid and not request.session.get('admin'):
        messages.error(request, "您没有权限修改此用户密码")
        return redirect('/user/settings/')

    user_object = models.UserInfo.objects.filter(id=nid).first()
    if not user_object:
        messages.error(request, "用户不存在")
        return redirect('/home/')

    if request.method == "GET":
        form = PasswordChangeForm(user=user_object)
        context = {
            "form": form,
            "title": "修改密码",
        }
        return render(request, 'change_password.html', context)

    form = PasswordChangeForm(data=request.POST, user=user_object)
    if form.is_valid():
        # 获取新密码并更新用户对象
        new_password = form.cleaned_data.get('new_password')
        user_object.password = new_password  # 直接赋值，不加密
        user_object.save()

        messages.success(request, "密码修改成功")
        return redirect('/user/settings/')

    context = {
        "form": form,
        "title": "修改密码",
    }
    return render(request, 'change_password.html', context)


def user_delete(request, nid):
    '''删除用户'''
    models.UserInfo.objects.filter(id=nid).delete()
    if request.session.get('info') and request.session['info'].get('id') == nid:
        request.session.flush()
    return redirect('/user/list/')


# 修改：评分相关视图函数 - 改为基于Game模型
def rate_game(request, game_id):
    """给游戏评分并评价"""
    if not request.session.get('info'):
        return JsonResponse({'status': False, 'msg': '请先登录'})

    user_id = request.session['info']['id']
    try:
        rating_value = float(request.POST.get('rating', 0))
        comment_text = request.POST.get('comment', '').strip()
        if rating_value < 0 or rating_value > 10:
            return JsonResponse({'status': False, 'msg': '评分必须在0-10之间'})
        if not comment_text:
            return JsonResponse({'status': False, 'msg': '请填写评价内容'})

        game = get_object_or_404(Game, id=game_id)

        rating_obj, created = models.GameRating.objects.update_or_create(
            user_id=user_id,
            game=game,
            defaults={'rating': Decimal(str(rating_value)), 'comment': comment_text}
        )

        avg_rating = models.GameRating.objects.filter(game=game).aggregate(Avg('rating'))['rating__avg']

        game.avg_rating = Decimal(str(round(avg_rating or 0, 1)))
        game.rating_count = models.GameRating.objects.filter(game=game).count()
        game.save()

        return JsonResponse({
            'status': True,
            'msg': '评价成功',
            'rating': float(rating_value),
            'avg_rating': round(avg_rating or 0, 1),
            'rating_count': models.GameRating.objects.filter(game=game).count()
        })

    except Exception as e:
        return JsonResponse({'status': False, 'msg': f'评分失败: {str(e)}'})


def get_game_rating_info(request, game_id):
    """获取游戏评分信息"""
    try:
        game = get_object_or_404(Game, id=game_id)
        ratings = models.GameRating.objects.filter(game=game)
        avg_rating = ratings.aggregate(Avg('rating'))['rating__avg']
        rating_count = ratings.count()

        user_rating = None
        if request.session.get('info'):
            user_id = request.session['info']['id']
            user_rating_obj = ratings.filter(user_id=user_id).first()
            if user_rating_obj:
                user_rating = float(user_rating_obj.rating)

        return JsonResponse({
            'avg_rating': round(avg_rating or 0, 1),
            'rating_count': rating_count,
            'user_rating': user_rating
        })
    except Exception as e:
        return JsonResponse({'error': str(e)})


def game_ratings(request):
    """游戏评分页面 - 显示所有游戏，包括没有评分的游戏"""
    # 获取筛选参数
    category = request.GET.get('category', '')
    sort_by = request.GET.get('sort', 'avg_rating')  # 默认按平均评分排序
    search_query = request.GET.get('q', '')

    # 构建查询条件 - 显示所有游戏，包括没有评分的
    # 修复：使用不同的别名避免与模型字段冲突
    games_with_ratings = models.Game.objects.select_related('type').annotate(
        calculated_avg_rating=Avg('gamerating__rating'),  # 使用不同的别名
        calculated_rating_count=Count('gamerating')  # 使用不同的别名
    )

    # 应用搜索条件
    if search_query:
        games_with_ratings = games_with_ratings.filter(name__icontains=search_query)

    # 应用分类筛选
    if category:
        games_with_ratings = games_with_ratings.filter(type__type=category)

    # 应用排序 - 使用别名
    if sort_by == 'avg_rating':
        games_with_ratings = games_with_ratings.order_by('-calculated_avg_rating')
    elif sort_by == 'rating_count':
        games_with_ratings = games_with_ratings.order_by('-calculated_rating_count')
    else:
        games_with_ratings = games_with_ratings.order_by('-calculated_avg_rating')

    # 分页
    page_object = Pagination(request, games_with_ratings, page_size=9)

    # 获取所有游戏类型用于筛选
    all_game_types = models.GameType.objects.all()

    # 修复：将计算的值赋给字典的别名
    for game in page_object.queryset:
        if hasattr(game, 'calculated_avg_rating'):
            game.avg_rating = game.calculated_avg_rating
        if hasattr(game, 'calculated_rating_count'):
            game.rating_count = game.calculated_rating_count

    # 检查用户是否为管理员（用于显示创建游戏按钮）
    is_admin = request.session.get('admin') is not None

    context = {
        'games_with_ratings': page_object.queryset,
        'page_string': page_object.html(),
        'all_game_types': all_game_types,
        'current_category': category,
        'current_sort': sort_by,
        'search_query': search_query,
        'title': '游戏评分',
        'is_admin': is_admin  # 传递管理员状态到模板
    }

    return render(request, 'game_ratings.html', context)


def game_rating_detail(request, game_id):
    """游戏评分详情页面"""
    game = get_object_or_404(models.Game, id=game_id)

    # 获取该游戏的评分信息
    ratings = models.GameRating.objects.filter(game=game).select_related('user')
    avg_rating = ratings.aggregate(Avg('rating'))['rating__avg']
    rating_count = ratings.count()

    # 获取评分分布
    rating_distribution = {}
    for i in range(11):  # 0.0到10.0
        rating_value = Decimal(f"{i / 1:.1f}")
        rating_distribution[str(rating_value)] = ratings.filter(rating=rating_value).count()

    # 获取用户评分信息
    user_rating = None
    user_comment = ''
    if request.session.get('info'):
        user_id = request.session['info']['id']
        user_rating_obj = ratings.filter(user_id=user_id).first()
        if user_rating_obj:
            user_rating = float(user_rating_obj.rating)
            user_comment = user_rating_obj.comment or ''

    # 检查用户是否为管理员（用于显示编辑按钮）
    is_admin = request.session.get('admin') is not None

    context = {
        'game': game,
        'avg_rating': round(avg_rating or 0, 1) if avg_rating else 0.0,
        'rating_count': rating_count,
        'user_rating': user_rating,
        'user_comment': user_comment,
        'all_ratings': ratings.order_by('-created_at')[:20],
        'rating_distribution': rating_distribution,
        'title': f"{game.name} - 评分详情",
        'is_admin': is_admin
    }

    return render(request, 'game_rating_detail.html', context)

def game_edit(request, game_id):
    """编辑游戏"""
    # 验证权限（仅管理员可编辑）
    if not request.session.get('admin'):
        messages.error(request, "只有管理员才能编辑游戏")
        return redirect('/ratings/')

    game = get_object_or_404(models.Game, id=game_id)

    if request.method == 'POST':
        form = GameModelForm(request.POST, request.FILES, instance=game)
        if form.is_valid():
            form.save()
            messages.success(request, "游戏信息已更新")
            return redirect(f'/ratings/{game_id}/')
    else:
        form = GameModelForm(instance=game)

    context = {
        'form': form,
        'game': game,
        'title': f'编辑游戏 - {game.name}'
    }
    return render(request, 'game_edit.html', context)

def game_delete(request, game_id):
    """删除游戏"""
    # 验证权限（仅管理员可删除）
    if not request.session.get('admin'):
        return JsonResponse({'status': False, 'msg': '只有管理员才能删除游戏'})

    try:
        game = get_object_or_404(models.Game, id=game_id)
        game.delete()
        return JsonResponse({'status': True, 'msg': '游戏删除成功'})
    except Exception as e:
        return JsonResponse({'status': False, 'msg': f'删除失败: {str(e)}'})



# 修正：修改plate函数以包含评分信息
def plate(request, nid):
    '''板块'''
    data_dict = {}
    data_dict['plate'] = nid
    search_data = request.GET.get('q', '')
    if search_data:  # 检查变量 search_data 是否为 "真值"
        data_dict["title__contains"] = search_data

    # 使用annotate计算每个帖子的评论数量
    queryset = models.Post.objects.filter(**data_dict).annotate(comment_count=Count('comment')).order_by('-datetime')

    page_object = Pagination(request, queryset)
    all_plates = Plate.objects.all()

    # 获取当前板块
    current_plate = get_object_or_404(Plate, id=nid)

    # 获取当前板块的轮播图图片（image1, image2, image3）
    carousel_images = []
    if current_plate.image1:
        carousel_images.append(current_plate.image1.url)
    if current_plate.image2:
        carousel_images.append(current_plate.image2.url)
    if current_plate.image3:
        carousel_images.append(current_plate.image3.url)

    # 如果板块没有上传轮播图图片，使用默认图片
    if not carousel_images:
        carousel_images = [
            "https://mval.qpic.cn/common/a80362a8e1526168a3d392d0b757b975.jpg/0",
            "https://mval.qpic.cn/common/85ceba926a5fa2ba5add8c53c80abf24.jpg/0",
            "https://mval.qpic.cn/common/833d2360d5e0a6038425ced61312f839.jpg/0"
        ]

    context = {
        'queryset': page_object.queryset,
        'page_string': page_object.html(),
        'all_plates': all_plates,
        'search_data': search_data,
        'id': nid,
        'current_plate_id': nid,
        'current_plate': current_plate,
        'carousel_images': carousel_images,  # 传递轮播图图片到模板
    }
    return render(request, 'plate.html', context)


def plate_list(request):
    """板块列表"""
    # 获取所有板块并按id排序
    data_dict = {}
    category = request.GET.get('category', '')
    search_data = request.GET.get('q', '')

    # 如果有搜索条件，添加到查询条件中
    if search_data:
        data_dict["name__contains"] = search_data

    # 获取所有板块
    queryset = Plate.objects.filter(**data_dict)

    # 如果有类别筛选参数
    if category:
        queryset = queryset.filter(type__type=category)  # 使用正确的字段名

    queryset = queryset.order_by('id')

    page_object = Pagination(request, queryset, page_size=9)

    # 检查用户是否为管理员（用于显示编辑按钮）
    is_admin = request.session.get('admin', False)

    # 获取所有游戏类型用于显示类别导航
    all_gametypes = models.GameType.objects.all()

    context = {
        'all_plates': page_object.queryset,
        'page_string': page_object.html(),
        'is_admin': is_admin,
        'title': '板块',
        'category_filter': category,
        'search_data': search_data,
        'all_gametypes': all_gametypes
    }
    return render(request, 'plate_list.html', context)


def plate_add(request):
    '''添加板块（含图片上传）'''
    if request.method == 'GET':
        form = PlateModelForm()
        return render(request, 'plate_add.html', {'form': form})

    # 处理POST提交（含文件上传）
    form = PlateModelForm(data=request.POST, files=request.FILES)  # 注意必须传入files参数
    if form.is_valid():
        form.save()  # 自动保存图片到 MEDIA_ROOT/plate_images/
        return redirect('/plate/list/')  # 跳转到板块列表

    return render(request, 'plate_add.html', {'form': form})


# views.py 中编辑板块的视图函数
def plate_edit(request, nid):
    '''编辑板块'''
    plate = Plate.objects.get(id=nid)

    # 验证权限（仅管理员可删除）
    if not request.session.get('admin'):
        messages.error(request, "只有管理员才能编辑板块")
        return redirect(f'/plate/list/')

    if request.method == 'POST':
        form = PlateModelForm(request.POST, request.FILES, instance=plate)  # 关键：instance参数应传给表单
        if form.is_valid():
            form.save()
            return redirect('/plate/list/')
    else:
        form = PlateModelForm(instance=plate)  # 编辑时传入instance

    return render(request, 'plate_edit.html', {'form': form, 'plate': plate})


def plate_delete(request, nid):
    """删除板块"""
    plate = get_object_or_404(Plate, id=nid)

    # 验证权限（仅管理员可删除）
    if not request.session.get('admin'):
        messages.error(request, "只有管理员才能删除板块")
        return redirect(f'/plate/list/')

    if request.method == 'POST':
        plate.delete()
        messages.success(request, "板块已成功删除")
        return redirect('/plate/list/')  # 删除后跳转到板块列表


def information_list(request):
    """资讯列表"""
    # 获取所有类型为资讯的帖子（type_id=3）
    information_posts = models.Post.objects.filter(type_id=3).order_by('-datetime')

    # 分页处理
    page_object = Pagination(request, information_posts, page_size=10)

    context = {
        'information_posts': page_object.queryset,
        'page_string': page_object.html(),
        'title': '游戏资讯'
    }
    return render(request, 'information_list.html', context)


def game_add(request):
    """添加游戏"""
    # 验证权限（仅管理员可添加游戏）
    if not request.session.get('admin'):
        messages.error(request, "只有管理员才能添加游戏")
        return redirect('/ratings/')

    if request.method == 'GET':
        form = GameModelForm()
        return render(request, 'game_add.html', {'form': form})


def follow_user(request):
    """关注/取关用户"""
    if not request.session.get('info'):
        return JsonResponse({'status': False, 'msg': '请先登录'})

    if request.method != 'POST':
        return JsonResponse({'status': False, 'msg': '请求方式错误'})

    current_user_id = request.session['info']['id']
    target_user_id = int(request.POST.get('user_id', 0))

    if current_user_id == target_user_id:
        return JsonResponse({'status': False, 'msg': '不能关注自己'})

    try:
        target_user = get_object_or_404(models.UserInfo, id=target_user_id)
        existing = models.UserFollow.objects.filter(
            follower_id=current_user_id, followed_id=target_user_id
        )

        if existing.exists():
            existing.delete()
            return JsonResponse({'status': True, 'action': 'unfollow', 'msg': '已取消关注'})
        else:
            models.UserFollow.objects.create(
                follower_id=current_user_id,
                followed_id=target_user_id
            )
            return JsonResponse({'status': True, 'action': 'follow', 'msg': '关注成功'})
    except Exception as e:
        return JsonResponse({'status': False, 'msg': f'操作失败: {str(e)}'})


def post_favorite(request, nid):
    """帖子收藏/取消收藏功能"""
    if not request.session.get('info'):
        return JsonResponse({'status': False, 'msg': 'not_login'})

    user_id = request.session['info']['id']
    post = models.Post.objects.filter(id=nid).first()
    if not post:
        return JsonResponse({'status': False, 'msg': '帖子不存在'})

    try:
        favorite_obj = models.PostFavorite.objects.filter(user_id=user_id, post=post).first()
        if favorite_obj:
            favorite_obj.delete()
            action = 'unfavorite'
        else:
            models.PostFavorite.objects.create(user_id=user_id, post=post)
            if user_id != post.author_id:
                models.Notification.objects.create(
                    recipient_id=post.author_id,
                    actor_id=user_id,
                    post=post,
                    notification_type='favorite'
                )
            action = 'favorite'

        return JsonResponse({
            'status': True,
            'action': action,
            'favorites_count': post.favorites.count()
        })
    except Exception as e:
        return JsonResponse({'status': False, 'msg': f'操作失败: {str(e)}'})


def favorites_list(request):
    """收藏列表页"""
    if not request.session.get('info'):
        return redirect('/login/')

    user_id = request.session['info']['id']
    queryset = models.PostFavorite.objects.filter(user_id=user_id).order_by('-created_at')

    page_object = Pagination(request, queryset, page_size=5)

    context = {
        'queryset': page_object.queryset,
        'page_string': page_object.html(),
        'title': '我的收藏'
    }
    return render(request, 'favorites_list.html', context)


def notifications_list(request):
    """消息通知列表"""
    if not request.session.get('info'):
        return redirect('/login/')

    user_id = request.session['info']['id']

    queryset = models.Notification.objects.filter(
        recipient_id=user_id
    ).select_related('actor', 'post')

    from app01.utils.pagination import Pagination

    page_object = Pagination(request, queryset, page_size=10)

    context = {
        'notifications': page_object.queryset,
        'page_string': page_object.html(),
        'unread_count': models.Notification.objects.filter(
            recipient_id=user_id, is_read=False
        ).count(),
        'title': '消息通知',
    }
    return render(request, 'notifications.html', context)


@csrf_exempt
def notification_read(request):
    """标记单条通知为已读"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持 POST 请求'}, status=405)
    if not request.session.get('info'):
        return JsonResponse({'error': '未登录'}, status=401)
    import json
    try:
        data = json.loads(request.body)
        nid = data.get('id')
    except Exception:
        return JsonResponse({'error': '参数错误'}, status=400)
    if not nid:
        return JsonResponse({'error': '缺少通知ID'}, status=400)
    user_id = request.session['info']['id']
    updated = models.Notification.objects.filter(
        id=nid, recipient_id=user_id, is_read=False
    ).update(is_read=True)
    if updated == 0:
        return JsonResponse({'error': '通知不存在或已读'}, status=404)
    unread_count = models.Notification.objects.filter(
        recipient_id=user_id, is_read=False
    ).count()
    return JsonResponse({'success': True, 'unread_count': unread_count})


@csrf_exempt
def notification_read_all(request):
    """标记所有通知为已读"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持 POST 请求'}, status=405)
    if not request.session.get('info'):
        return JsonResponse({'error': '未登录'}, status=401)
    user_id = request.session['info']['id']
    updated = models.Notification.objects.filter(
        recipient_id=user_id, is_read=False
    ).update(is_read=True)
    return JsonResponse({'success': True, 'updated_count': updated, 'unread_count': 0})


def followers_list(request, user_id):
    """粉丝列表"""
    user = get_object_or_404(models.UserInfo, id=user_id)
    followers = models.UserFollow.objects.filter(followed=user).select_related('follower').order_by('-created_at')

    page_object = Pagination(request, followers, page_size=20)

    context = {
        'title': f'{user.name} 的粉丝',
        'list_type': 'followers',
        'target_user': user,
        'users': page_object.queryset,
        'page_string': page_object.html(),
        'total_count': followers.count(),
    }
    return render(request, 'follow_list.html', context)


def following_list(request, user_id):
    """关注列表"""
    user = get_object_or_404(models.UserInfo, id=user_id)
    following = models.UserFollow.objects.filter(follower=user).select_related('followed').order_by('-created_at')

    page_object = Pagination(request, following, page_size=20)

    context = {
        'title': f'{user.name} 关注的人',
        'list_type': 'following',
        'target_user': user,
        'users': page_object.queryset,
        'page_string': page_object.html(),
        'total_count': following.count(),
    }
    return render(request, 'follow_list.html', context)


def user_search(request):
    """搜索用户"""
    search_query = request.GET.get('q', '').strip()
    users = []
    total_count = 0

    if search_query:
        from django.db.models import Q
        users = models.UserInfo.objects.filter(
            Q(name__icontains=search_query)
        ).annotate(
            post_count=Count('post')
        ).order_by('-create_time')
        total_count = users.count()

        page_object = Pagination(request, users, page_size=12)
        users = page_object.queryset
    else:
        page_object = None

    context = {
        'users': users,
        'search_query': search_query,
        'total_count': total_count,
        'page_string': page_object.html() if page_object else '',
        'title': '用户搜索'
    }
    return render(request, 'user_search.html', context)


def ai_chat_page(request):
    """AI 游戏助手页面"""
    sessions = []
    if request.session.get('info'):
        user_id = request.session['info']['id']
        # 查询每个会话的最新消息作为摘要
        from django.db.models import Max
        session_records = models.AIChatRecord.objects.filter(
            user_id=user_id
        ).values('session_id').annotate(
            last_time=Max('created_at'),
            msg_count=Count('id')
        ).order_by('-last_time')[:20]

        for sr in session_records:
            sid = sr['session_id']
            first_msg = models.AIChatRecord.objects.filter(
                session_id=sid, role='user'
            ).first()
            sessions.append({
                'session_id': sid,
                'title': first_msg.content[:30] if first_msg else '新对话',
                'time': sr['last_time'],
                'count': sr['msg_count'],
            })

    context = {
        'title': 'AI 游戏助手',
        'sessions': sessions,
    }
    return render(request, 'ai_chat.html', context)


@csrf_exempt
def ai_chat_api(request):
    """AI 助手 API - 调用 DeepSeek 接口"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持 POST 请求'}, status=405)

    import json
    from django.conf import settings

    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        history = data.get('history', [])
    except Exception:
        return JsonResponse({'error': '请求数据格式错误'}, status=400)

    if not user_message:
        return JsonResponse({'error': '消息不能为空'}, status=400)

    if not request.session.get('info'):
        return JsonResponse({'error': '请先登录'}, status=401)
    user_id = request.session['info']['id']

    api_key = getattr(settings, 'DEEPSEEK_API_KEY', '')
    if not api_key:
        return JsonResponse({'error': 'AI 服务未配置，请联系管理员'}, status=503)

    system_prompt = """你是一个专业的游戏论坛AI助手，名字叫"游灵"。你的特点：
1. 专注回答游戏相关问题（游戏推荐、攻略、评测、发售日期、配置要求等）
2. 回答简洁有料，不超过200字，必要时可以分点
3. 用中文回答，语气友好自然，像朋友聊天一样
4. 如果问题与游戏无关，礼貌地引导回游戏话题
5. 可以适当使用emoji增加趣味性"""

    messages = [{'role': 'system', 'content': system_prompt}]

    for msg in history[-10:]:
        role = msg.get('role', 'user')
        content = msg.get('content', '')
        if content:
            messages.append({'role': role, 'content': content})

    messages.append({'role': 'user', 'content': user_message})

    try:
        import urllib.request
        import ssl

        req_data = json.dumps({
            'model': getattr(settings, 'DEEPSEEK_MODEL', 'deepseek-chat'),
            'messages': messages,
            'max_tokens': 1024,
            'temperature': 0.7,
        }).encode('utf-8')

        base_url = getattr(settings, 'DEEPSEEK_API_URL', 'https://api.deepseek.com').rstrip('/')
        req = urllib.request.Request(
            base_url + '/chat/completions',
            data=req_data,
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {api_key}',
            },
            method='POST',
        )

        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            result = json.loads(resp.read().decode('utf-8'))

        ai_reply = result['choices'][0]['message']['content']

        # 保存聊天记录到数据库
        session_id = data.get('session_id', '')
        if not session_id:
            import uuid
            session_id = uuid.uuid4().hex[:16]
        models.AIChatRecord.objects.create(
            user_id=user_id,
            session_id=session_id,
            role='user',
            content=user_message,
        )
        models.AIChatRecord.objects.create(
            user_id=user_id,
            session_id=session_id,
            role='assistant',
            content=ai_reply,
        )
        return JsonResponse({'reply': ai_reply, 'session_id': session_id})

    except urllib.error.HTTPError as e:
        err_body = ''
        try:
            err_body = e.read().decode('utf-8', errors='ignore')
        except Exception:
            pass
        if e.code == 401:
            return JsonResponse({'error': 'API Key 无效或已过期，请检查配置'}, status=503)
        elif e.code == 402:
            return JsonResponse({'error': 'API 余额不足，请联系管理员充值'}, status=503)
        elif e.code == 429:
            return JsonResponse({'error': '请求太频繁，请稍后再试'}, status=429)
        else:
            return JsonResponse({'error': f'AI 服务错误({e.code}): {err_body[:200]}'}, status=502)
    except Exception as e:
        err_msg = str(e)
        if 'connection' in err_msg.lower() or 'timeout' in err_msg.lower():
            return JsonResponse({'error': '无法连接到 AI 服务，请检查网络'}, status=502)
        else:
            return JsonResponse({'error': f'请求失败: {err_msg}'}, status=500)


@csrf_exempt
def ai_chat_history(request):
    """加载指定会话的聊天记录"""
    if request.method != 'GET':
        return JsonResponse({'error': '仅支持 GET 请求'}, status=405)
    if not request.session.get('info'):
        return JsonResponse({'error': '请先登录'}, status=401)
    session_id = request.GET.get('session_id', '').strip()
    if not session_id:
        return JsonResponse({'error': '缺少 session_id'}, status=400)
    user_id = request.session['info']['id']
    records = models.AIChatRecord.objects.filter(
        user_id=user_id, session_id=session_id
    ).order_by('created_at')
    messages = []
    for r in records:
        messages.append({
            'role': r.role,
            'content': r.content,
            'time': r.created_at.strftime('%Y-%m-%d %H:%M'),
        })
    return JsonResponse({'messages': messages, 'session_id': session_id})


@csrf_exempt
def ai_chat_delete_session(request):
    """删除某个会话的所有聊天记录"""
    if request.method != 'POST':
        return JsonResponse({'error': '仅支持 POST 请求'}, status=405)
    if not request.session.get('info'):
        return JsonResponse({'error': '请先登录'}, status=401)
    import json
    try:
        data = json.loads(request.body)
        session_id = data.get('session_id', '').strip()
    except Exception:
        return JsonResponse({'error': '参数错误'}, status=400)
    if not session_id:
        return JsonResponse({'error': '缺少 session_id'}, status=400)
    user_id = request.session['info']['id']
    deleted, _ = models.AIChatRecord.objects.filter(
        user_id=user_id, session_id=session_id
    ).delete()
    return JsonResponse({'success': True, 'deleted_count': deleted})