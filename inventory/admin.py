from django.contrib import admin

from .models import (
    UserProfile,
    Category,
    Product,
    Customer,
    Sale,
    SaleItem
)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'sku',
        'category',
        'unit_price',
        'quantity',
        'reorder_level'
    )

    search_fields = ('name', 'sku')

    list_filter = ('category',)


admin.site.register(UserProfile)
admin.site.register(Category)
admin.site.register(Customer)
admin.site.register(Sale)
admin.site.register(SaleItem)