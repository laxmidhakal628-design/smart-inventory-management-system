from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import (
    Sum,
    F,
    Count,
    DecimalField,
    ExpressionWrapper,
)
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .models import Product, Category, Customer, Sale, SaleItem
from .forms import ProductForm, CategoryForm, CustomerForm


# ==================================================
# AUTHENTICATION
# ==================================================

def login_view(request):
    if request.user.is_authenticated:
        return redirect("inventory:dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user:
            login(request, user)
            return redirect("inventory:dashboard")

        messages.error(request, "Invalid username or password.")

    return render(request, "inventory/login.html")


@login_required
def logout_view(request):
    logout(request)
    return redirect("inventory:login")


# ==================================================
# DASHBOARD
# ==================================================

@login_required
def dashboard(request):
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    total_customers = Customer.objects.count()
    total_sales = Sale.objects.count()

    low_stock_products = Product.objects.filter(
        quantity__lte=F("reorder_level")
    ).order_by("quantity")[:5]

    total_inventory_value = Product.objects.aggregate(
        total=Sum(
            ExpressionWrapper(
                F("quantity") * F("unit_price"),
                output_field=DecimalField(
                    max_digits=14,
                    decimal_places=2
                )
            )
        )
    )["total"] or Decimal("0.00")

    recent_sales = Sale.objects.select_related(
        "customer", "user"
    ).order_by("-sale_date")[:5]

    today = timezone.localdate()

    today_sales = Sale.objects.filter(
        sale_date__date=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    context = {
        "total_products": total_products,
        "total_categories": total_categories,
        "total_customers": total_customers,
        "total_sales": total_sales,
        "low_stock_products": low_stock_products,
        "total_inventory_value": total_inventory_value,
        "recent_sales": recent_sales,
        "today_sales": today_sales,
    }

    return render(request, "inventory/dashboard.html", context)


# ==================================================
# PRODUCTS
# ==================================================

@login_required
def product_list(request):
    search = request.GET.get("search", "").strip()

    products = Product.objects.select_related(
        "category"
    ).order_by("name")

    if search:
        products = products.filter(
            name__icontains=search
        ) | products.filter(
            sku__icontains=search
        )

    return render(request, "inventory/product_list.html", {
        "products": products,
        "search": search,
    })


@login_required
def product_create(request):
    form = ProductForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Product added successfully.")
        return redirect("inventory:product_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Add Product",
        "back_url": "inventory:product_list",
    })


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)

    form = ProductForm(
        request.POST or None,
        instance=product
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Product updated successfully.")
        return redirect("inventory:product_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Edit Product",
        "back_url": "inventory:product_list",
    })


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        product.delete()
        messages.success(request, "Product deleted successfully.")

    return redirect("inventory:product_list")


# ==================================================
# CATEGORIES
# ==================================================

@login_required
def category_list(request):
    categories = Category.objects.annotate(
        product_count=Count("products")
    ).order_by("category_name")

    return render(request, "inventory/category_list.html", {
        "categories": categories,
    })


@login_required
def category_create(request):
    form = CategoryForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category added successfully.")
        return redirect("inventory:category_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Add Category",
        "back_url": "inventory:category_list",
    })


@login_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)

    form = CategoryForm(
        request.POST or None,
        instance=category
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category updated successfully.")
        return redirect("inventory:category_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Edit Category",
        "back_url": "inventory:category_list",
    })


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)

    if request.method == "POST":
        try:
            category.delete()
            messages.success(request, "Category deleted successfully.")

        except Exception as e:
            print("CATEGORY DELETE ERROR:", repr(e))

            messages.error(
                request,
                "This category cannot be deleted because products may be using it."
            )

    return redirect("inventory:category_list")


# ==================================================
# INVENTORY
# ==================================================

@login_required
def inventory_list(request):
    products = Product.objects.select_related(
        "category"
    ).order_by("quantity")

    low_stock_count = products.filter(
        quantity__lte=F("reorder_level")
    ).count()

    return render(request, "inventory/inventory_list.html", {
        "products": products,
        "low_stock_count": low_stock_count,
    })


# ==================================================
# CUSTOMERS
# ==================================================

@login_required
def customer_list(request):
    search = request.GET.get("search", "").strip()

    customers = Customer.objects.all().order_by("name")

    if search:
        customers = customers.filter(
            name__icontains=search
        ) | customers.filter(
            phone__icontains=search
        )

    return render(request, "inventory/customer_list.html", {
        "customers": customers,
        "search": search,
    })


@login_required
def customer_create(request):
    form = CustomerForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Customer added successfully.")
        return redirect("inventory:customer_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Add Customer",
        "back_url": "inventory:customer_list",
    })


@login_required
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)

    form = CustomerForm(
        request.POST or None,
        instance=customer
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Customer updated successfully.")
        return redirect("inventory:customer_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Edit Customer",
        "back_url": "inventory:customer_list",
    })


@login_required
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)

    if request.method == "POST":
        customer.delete()
        messages.success(request, "Customer deleted successfully.")

    return redirect("inventory:customer_list")


# ==================================================
# SALES
# ==================================================

@login_required
def sales_list(request):
    sales = Sale.objects.select_related(
        "customer", "user"
    ).order_by("-sale_date")

    return render(request, "inventory/sales_list.html", {
        "sales": sales,
    })


@login_required
def sale_create(request):
    products = Product.objects.filter(
        quantity__gt=0
    ).order_by("name")

    customers = Customer.objects.all().order_by("name")

    if request.method == "POST":

        customer_id = request.POST.get("customer")
        product_ids = request.POST.getlist("product")
        quantities = request.POST.getlist("quantity")

        if not product_ids or len(product_ids) != len(quantities):
            messages.error(
                request,
                "Please add at least one valid product."
            )
            return redirect("inventory:sale_create")

        try:
            with transaction.atomic():

                # Get selected customer
                customer = None

                if customer_id:
                    customer = Customer.objects.get(
                        pk=customer_id
                    )

                sale_lines = []
                total_amount = Decimal("0.00")

                # Validate products and calculate sale total
                for product_id, quantity_value in zip(
                    product_ids,
                    quantities
                ):

                    product = Product.objects.select_for_update().get(
                        pk=product_id
                    )

                    quantity = int(quantity_value)

                    if quantity <= 0:
                        raise ValueError(
                            "Quantity must be greater than zero."
                        )

                    if quantity > product.quantity:
                        raise ValueError(
                            f"Not enough stock for {product.name}. "
                            f"Available quantity: {product.quantity}."
                        )

                    line_total = product.unit_price * quantity

                    total_amount += line_total

                    sale_lines.append(
                        (product, quantity, line_total)
                    )

                # Create main sale record
                sale = Sale.objects.create(
                    user=request.user,
                    customer=customer,
                    total_amount=total_amount,
                )

                # Create sale items and deduct stock
                for product, quantity, line_total in sale_lines:

                    SaleItem.objects.create(
                        sale=sale,
                        product=product,
                        quantity=quantity,
                        unit_price=product.unit_price
                    )

                    product.quantity -= quantity

                    product.save(
                        update_fields=["quantity"]
                    )

            messages.success(
                request,
                "Sale recorded successfully."
            )

            return redirect(
                "inventory:sale_detail",
                pk=sale.pk
            )

        except (
            Product.DoesNotExist,
            Customer.DoesNotExist,
            ValueError,
            InvalidOperation,
            TypeError,
        ) as e:

            print("SALE VALIDATION ERROR:", repr(e))

            messages.error(
                request,
                str(e)
            )

        except Exception as e:

            print("SALE ERROR:", repr(e))

            messages.error(
                request,
                f"Sale failed: {str(e)}"
            )

    return render(request, "inventory/sale_create.html", {
        "products": products,
        "customers": customers,
    })


@login_required
def sale_detail(request, pk):
    sale = get_object_or_404(
        Sale.objects.select_related(
            "customer",
            "user"
        ),
        pk=pk
    )

    items = sale.items.select_related(
        "product"
    ).all()

    return render(request, "inventory/sale_detail.html", {
        "sale": sale,
        "items": items,
    })


# ==================================================
# REPORTS
# ==================================================

@login_required
def reports(request):
    today = timezone.localdate()

    # Today's sales
    today_sales = Sale.objects.filter(
        sale_date__date=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    # Current month's sales
    monthly_sales = Sale.objects.filter(
        sale_date__year=today.year,
        sale_date__month=today.month
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    # Total revenue
    total_revenue = Sale.objects.aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    # Total transactions
    total_transactions = Sale.objects.count()

    # Low-stock products
    low_stock_count = Product.objects.filter(
        quantity__lte=F("reorder_level")
    ).count()

    # Inventory value
    inventory_value = Product.objects.aggregate(
        total=Sum(
            ExpressionWrapper(
                F("quantity") * F("unit_price"),
                output_field=DecimalField(
                    max_digits=14,
                    decimal_places=2
                )
            )
        )
    )["total"] or Decimal("0.00")

    # Recent sales
    recent_sales = Sale.objects.select_related(
        "customer",
        "user"
    ).order_by("-sale_date")[:10]

    return render(request, "inventory/reports.html", {
        "today_sales": today_sales,
        "monthly_sales": monthly_sales,
        "total_revenue": total_revenue,
        "total_transactions": total_transactions,
        "low_stock_count": low_stock_count,
        "inventory_value": inventory_value,
        "recent_sales": recent_sales,
    })