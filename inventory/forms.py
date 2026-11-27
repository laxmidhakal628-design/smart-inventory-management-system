from django import forms
from .models import Product, Category, Customer


class StyledModelForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            field.widget.attrs['class'] = 'form-control'


class ProductForm(StyledModelForm):

    class Meta:

        model = Product

        fields = [
            'name',
            'sku',
            'category',
            'unit_price',
            'quantity',
            'reorder_level',
            'description'
        ]


class CategoryForm(StyledModelForm):

    class Meta:

        model = Category

        fields = [
            'category_name',
            'description'
        ]


class CustomerForm(StyledModelForm):

    class Meta:

        model = Customer

        fields = [
            'name',
            'phone',
            'email'
        ]