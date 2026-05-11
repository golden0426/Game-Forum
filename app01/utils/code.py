import random
import string
from PIL import Image, ImageDraw, ImageFont, ImageFilter


def check_code(length=4, width=180, height=70, 干扰线数量=2, 噪点数量=20):
    """
    生成随机验证码图片

    参数:
        length: 验证码字符长度
        width: 图片宽度
        height: 图片高度
        干扰线数量: 图片中的干扰线数量
        噪点数量: 图片中的噪点数量

    返回:
        验证码图片对象和对应的验证码字符串
    """
    # 随机生成验证码字符
    chars = string.ascii_letters + string.digits  # 包含所有大小写字母和数字
    captcha_text = ''.join(random.choice(chars) for _ in range(length))

    # 创建图片对象，背景色随机
    image = Image.new('RGB', (width, height), (random.randint(200, 255),
                                               random.randint(200, 255),
                                               random.randint(200, 255)))

    # 创建画笔对象
    draw = ImageDraw.Draw(image)

    try:
        # 尝试加载系统字体
        font = ImageFont.truetype('字体.ttf', 50)  # Windows系统
    except:
        try:
            font = ImageFont.truetype('/Library/Fonts/Arial.ttf', 50)  # macOS系统
        except:
            # 如果没有找到字体，使用默认字体
            font = ImageFont.load_default()

    # 绘制验证码字符
    for i, char in enumerate(captcha_text):
        # 每个字符的颜色随机
        color = (random.randint(0, 150), random.randint(0, 150), random.randint(0, 150))
        draw.text((30 * i + 10, 5), char, font=font, fill=color)

    # 绘制干扰线
    for _ in range(干扰线数量):
        line_color = (random.randint(0, 150), random.randint(0, 150), random.randint(0, 150))
        draw.line([(random.randint(0, width), random.randint(0, height)),
                   (random.randint(0, width), random.randint(0, height))],
                  fill=line_color, width=2)

    # 绘制噪点
    for _ in range(噪点数量):
        point_color = (random.randint(0, 150), random.randint(0, 150), random.randint(0, 150))
        draw.point([random.randint(0, width), random.randint(0, height)], fill=point_color)
        # 可以添加一些小线段作为噪点
        x, y = random.randint(0, width), random.randint(0, height)
        draw.line([(x, y), (x + 1, y + 1)], fill=point_color, width=2)

    # 添加模糊效果，使验证码更难识别
    image = image.filter(ImageFilter.GaussianBlur(radius=0.5))

    return image, captcha_text