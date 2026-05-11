'''
自定义的分页组件，要用这个分页组件，需要做如下几件事
在视图函数中：
    def mobile_list(request):
        1.根据自己的情况筛选数据
        queryset = models.PrettyNum.objects.all()
        2。实例化分页对象
        # 分页
        page_object = Pagination(request,queryset)

        context = {
                   'queryset': page_object.queryset,  #分完页的数据
                   'page_string': page_object.html(),  # 生成的页码
                    }

        # 将参数传入模版
        return render(request, 'mobile_list.html', context)

在HTML页面中：
    {% for obj in queryset %}
        {{obj.xx}}
    {% endfor %}


    <ul class="pagination">
        {{ page_string }}
    </ul>

'''
import copy

from django.utils.safestring import mark_safe

class Pagination(object):
    def __init__(self, request, queryset, page_size=5, page_param='page',plus = 3):
        '''
            request：请求的对象
            queryset：查询到符合条件的数据（根据这个数据给它进行分页处理）
            page_size：每页显示多少条数据
            page_param：在url中传递的获取分页的参数，例如：‘/mobile/list/?page=1’中的page
            plus：显示当前页的前或后几页
        '''
        query_dict=copy.deepcopy(request.GET)
        query_dict._mutable = True
        self.query_dict = query_dict


        page = request.GET.get(page_param, '1')
        if page.isdecimal():  # 判断字符串是否只包含十进制数字字符
            page = int(page)  # 转换为整形
        else:
            page = 1
        self.page = page
        self.page_size = page_size
        self.page_param = page_param
        self.start = (self.page - 1) * self.page_size  # 显示的开始条数
        self.end =self.page * self.page_size  # 显示的结束条数

        self.queryset = queryset[self.start:self.end]

        # 计算出总页码
        self.total_count = queryset.count()  # 数据库里总共的数据条数

        self.total_page, div = divmod(self.total_count, self.page_size)  # 使用divmod函数计算总条数除以每页条数的商和余数
        # 如果余数不为0，说明最后还有剩余数据，需要额外增加一页
        if div != 0:
            self.total_page += 1
        self.total_count = self.total_count

        # 计算出当前应该显示的页码
        self.plus = plus # 前或后的多少页

    def html(self):
        if self.total_page <= self.plus * 2 + 1:  # 当页数比较少的时候，可以直接显示全部页数
            self.start_page = 1
            self.end_page = self.total_page + 1
        else:  # 页数多时，只显示当前页码和前后plus页
            if self.page <= self.plus:
                self.start_page = 1
                self.end_page = 2 * self.plus + 1 + 1
            elif self.page > self.total_page - self.plus:
                self.start_page = self.total_page - self.plus * 2
                self.end_page = self.total_page + 1
            else:
                self.start_page = self.page - self.plus
                self.end_page = self.page + self.plus + 1

        # 计算出当前应该显示的页码
        if self.total_page <= self.plus * 2 + 1:  # 当页数比较少的时候，可以直接显示全部页数
            self.start_page = 1
            self.end_page = self.total_page + 1
        else:  # 页数多时，只显示当前页码和前后plus页
            if self.page <= self.plus:
                self.start_page = 1
                self.end_page = 2 * self.plus + 1 + 1
            elif self.page > self.total_page - self.plus:
                self.start_page = self.total_page - self.plus * 2
                self.end_page = self.total_page + 1
            else:
                self.start_page = self.page - self.plus
                self.end_page = self.page + self.plus + 1

        # 定义一个空列表
        page_str_list = []

        # 首页
        self.query_dict.setlist(self.page_param,[1])
        page_str_list.append('<li><a href="?{}">首页</a></li>'.format(self.query_dict.urlencode()))

        # 上一页
        if self.page > 1:
            self.query_dict.setlist(self.page_param, [self.page - 1])
            prev = '<li><a href="?{}" ><span aria-hidden="true">«</span></a></li>'.format(self.query_dict.urlencode())
        else:
            self.query_dict.setlist(self.page_param, [1])
            prev = '<li class="disabled"><a href="?{}" ><span aria-hidden="true">«</span></a></li>'.format(self.query_dict.urlencode())
        page_str_list.append(prev)

        # 页码
        for i in range(self.start_page, self.end_page):
            if i == self.page:
                self.query_dict.setlist(self.page_param, [i])
                page_str_list.append('<li class="active"><a href="?{}">{} </a></li>'.format(self.query_dict.urlencode(), i))
            else:
                self.query_dict.setlist(self.page_param, [i])
                page_str_list.append('<li><a href="?{}">{}</a></li>'.format(self.query_dict.urlencode(), i))

        # 下一页
        if self.page < self.total_page:
            self.query_dict.setlist(self.page_param, [self.page + 1])
            prev = '<li><a href="?{}" aria-label="Next"><span aria-hidden="true">»</span></a></li>'.format(self.query_dict.urlencode())
        else:
            self.query_dict.setlist(self.page_param, [self.total_page])
            prev = '<li class="disabled"><a href="?{}" aria-label="Next"><span aria-hidden="true">»</span></a></li>'.format(self.query_dict.urlencode())
        page_str_list.append(prev)

        # 尾页
        self.query_dict.setlist(self.page_param, [self.total_page])
        page_str_list.append('<li><a href="?{}">尾页</a></li>'.format(self.query_dict.urlencode()))

        # 搜索框
        # search_string = '''
        #                     <div style="float: right;width: 300px">
        #                         <form action="" method="get">
        #                             <div class="input-group">
        #                                 <input type="text" name="page" class="form-control" placeholder="Search for...">
        #                                 <span class="input-group-btn">
        #                                     <button class="btn btn-default" type="submit">
        #                                         <span class="glyphicon glyphicon-search" aria-hidden="true"></span>
        #                                     </button>
        #                                 </span>
        #                             </div><!-- /input-group -->
        #                         </form>
        #                     </div>
        #                     '''
        # page_str_list.append(search_string)

        # 将生成的HTML片段进行拼接
        page_string = mark_safe(''.join(page_str_list))
        return page_string
