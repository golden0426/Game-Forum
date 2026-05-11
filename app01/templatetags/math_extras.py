# app01/templatetags/math_extras.py
from django import template

register = template.Library()

@register.filter
def div(value, arg):
    '''除法过滤器'''
    try:
        if float(arg) == 0:
            return 0
        return float(value) / float(arg)
    except (ValueError, ZeroDivisionError, TypeError):
        return 0

@register.filter
def mul(value, arg):
    '''乘法过滤器'''
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def floatformat(value, arg):
    '''格式化浮点数'''
    try:
        return f"{float(value):.{int(arg)}f}"
    except (ValueError, TypeError):
        return value

@register.filter
def add(value, arg):
    '''加法过滤器'''
    try:
        return float(value) + float(arg)
    except (ValueError, TypeError):
        return 0