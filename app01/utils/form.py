# 1. 更新form.py中的密码修改表单
from django.core.validators import RegexValidator
from app01 import models
from django import forms
from app01.models import UserInfo, Post, Comment, Plate, Game
from app01.utils.bootstrap import BootStrapModelForm


class UserModelForm(BootStrapModelForm):
    confirm_password = forms.CharField(
        label='确认密码',
        widget=forms.PasswordInput,
        min_length=8,
        max_length=16,
        error_messages={
            'min_length': '密码长度不能少于8位',
            'max_length': '密码长度不能超过16位'
        }
    )

    class Meta:
        model = models.UserInfo
        fields = ['name', 'password', 'confirm_password', 'age', 'signature', 'gender', 'avatar']
        widgets = {
            'password': forms.PasswordInput(),
            'signature': forms.Textarea(attrs={'rows': 3}),
            'avatar': forms.FileInput(attrs={'accept': 'image/*', 'class': 'form-control'}),
            'age': forms.NumberInput(attrs={'min': 1, 'max': 120}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 设置头像字段为非必填
        self.fields['avatar'].required = False
        # 设置年龄字段的范围
        self.fields['age'].widget.attrs.update({'min': 1, 'max': 120})

    def clean_confirm_password(self):
        pwd = self.cleaned_data.get('password')
        confirm = self.cleaned_data.get('confirm_password')
        if pwd != confirm:
            raise forms.ValidationError("密码和确认密码不一致")
        return confirm


class UserEditModelForm(BootStrapModelForm):
    """用于编辑用户信息的表单（不包含密码）"""

    class Meta:
        model = models.UserInfo
        fields = ['name', 'age', 'signature', 'gender', 'avatar']
        widgets = {
            'signature': forms.Textarea(attrs={'rows': 3}),
            'avatar': forms.FileInput(attrs={'accept': 'image/*', 'class': 'form-control'}),
            'age': forms.NumberInput(attrs={'min': 1, 'max': 120}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 设置头像字段为非必填
        self.fields['avatar'].required = False
        # 设置年龄字段的范围
        self.fields['age'].widget.attrs.update({'min': 1, 'max': 120})


class PasswordChangeForm(BootStrapModelForm):
    """密码修改表单"""
    old_password = forms.CharField(
        label='当前密码',
        widget=forms.PasswordInput,
        required=True
    )
    new_password = forms.CharField(
        label='新密码',
        widget=forms.PasswordInput,
        required=True
    )
    confirm_new_password = forms.CharField(
        label='确认新密码',
        widget=forms.PasswordInput,
        required=True,
        min_length=8,
        max_length=16,
        error_messages={
            'min_length': '密码长度不能少于8位',
            'max_length': '密码长度不能超过16位'
        }
    )

    class Meta:
        model = models.UserInfo
        fields = ['old_password', 'new_password', 'confirm_new_password']

    def __init__(self, *args, **kwargs):
        # 从视图传入当前用户对象
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        old_password = self.cleaned_data.get('old_password')
        if self.user and self.user.password != old_password:
            raise forms.ValidationError("当前密码不正确")
        return old_password

    def clean_confirm_new_password(self):
        new_password = self.cleaned_data.get('new_password')
        confirm_new_password = self.cleaned_data.get('confirm_new_password')
        if new_password != confirm_new_password:
            raise forms.ValidationError("新密码和确认密码不一致")
        return confirm_new_password


class PlateModelForm(BootStrapModelForm):
    '''板块表单（含图片上传）'''

    class Meta:
        model = Plate
        fields = ['name', 'image', 'image1', 'image2', 'image3', 'type']


class PostModelForm(BootStrapModelForm):
    '''帖子'''

    class Meta:
        model = Post
        fields = ["title", 'text', 'type']
        widgets = {
            'datetime': forms.DateInput(
                attrs={
                    'class': 'form-control',  # 保持 Bootstrap 样式
                    'type': 'date'  # 关键：使用 HTML5 原生日期选择器
                },
                format='%Y-%m-%d'  # 关键：指定日期格式为HTML5兼容的YYYY-MM-DD
            )
        }


class CommentModelForm(BootStrapModelForm):
    '''评论'''

    class Meta:
        model = Comment
        fields = ['text']


# 在 form.py 中添加
class RegisterForm(BootStrapModelForm):
    name = forms.CharField(label='用户名', min_length=3, max_length=16)
    password = forms.CharField(label='密码', widget=forms.PasswordInput)
    confirm_password = forms.CharField(label='确认密码', widget=forms.PasswordInput)

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        if password != confirm_password:
            self.add_error('confirm_password', '两次密码不一致')
        return cleaned_data


# 添加游戏表单
class GameModelForm(BootStrapModelForm):
    '''游戏表单（含图片上传）'''

    class Meta:
        model = Game
        fields = ['name', 'description', 'image', 'developer', 'release_date', 'type']
        widgets = {
            'release_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                },
                format='%Y-%m-%d'
            )
        }
