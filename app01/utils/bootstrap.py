from django import forms

class BootStrap:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if field.widget.attrs: # 如果字段的部件（widget）已经有属性（attrs），则添加或覆盖class和placeholder属性
                field.widget.attrs['class']='form-control'
                field.widget.attrs['placeholder']=field.label
            else: # 如果没有属性，则创建一个新的属性字典
                field.widget.attrs = {'class': 'form-control', 'placeholder': field.label}

class BootStrapModelForm(BootStrap,forms.ModelForm):
    pass

class BootStrapForm(BootStrap,forms.Form):
    pass