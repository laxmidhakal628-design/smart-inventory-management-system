from django.contrib import admin
from .models import (
    UserProfile,
    Category,
    Product,
    Customer,
    Sale,
    SaleItem
)

admin.site.register(UserProfile)
admin.site.register(Category)
admin.site.register(Product)
admin.site.register(Customer)
admin.site.register(Sale)
admin.site.register(SaleItem)