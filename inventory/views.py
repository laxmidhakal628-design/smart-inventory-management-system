from decimal import Decimal, InvalidOperation
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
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

from .models import (
    UserProfile,
    Product,
    Category,
    Customer,
    Sale,
    SaleItem,
)

from .forms import (
    ProductForm,
    CategoryForm,
    CustomerForm,
)


# ==================================================
# ROLE-BASED ACCESS CONTROL
# ==================================================

def get_user_role(user):
    """
    Return the role of the logged-in user.
    Django superusers automatically receive ADMIN access.
    """

    if user.is_superuser:
        return "ADMIN"

    try:
        return user.profile.role
    except UserProfile.DoesNotExist:
        return None


def role_required(*allowed_roles):
    """
    Restrict a view to selected user roles.
    """

    def decorator(view_func):

        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            role = get_user_role(request.user)

            if role not in allowed_roles:
                raise PermissionDenied(
                    "You do not have permission to access this page."
                )

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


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

            # Ensure the user has a profile.
            UserProfile.objects.get_or_create(
                user=user,
                defaults={"role": "STAFF"}
            )

            login(request, user)

            return redirect("inventory:dashboard")

        messages.error(
            request,
            "Invalid username or password."
        )

    return render(request, "inventory/login.html")


@login_required
def logout_view(request):

    logout(request)

    return redirect("inventory:login")


# ==================================================
# DASHBOARD
# ==================================================

@login_required
@role_required("ADMIN", "OWNER", "STAFF")
def dashboard(request):

    role = get_user_role(request.user)

    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    total_customers = Customer.objects.count()

    sales_queryset = Sale.objects.all()

    # Staff can only see their own sales.
    if role == "STAFF":
        sales_queryset = sales_queryset.filter(
            user=request.user
        )

    total_sales = sales_queryset.count()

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

    recent_sales = sales_queryset.select_related(
        "customer",
        "user"
    ).order_by("-sale_date")[:5]

    today = timezone.localdate()

    today_sales = sales_queryset.filter(
        sale_date__date=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    context = {
        "user_role": role,
        "total_products": total_products,
        "total_categories": total_categories,
        "total_customers": total_customers,
        "total_sales": total_sales,
        "low_stock_products": low_stock_products,
        "total_inventory_value": total_inventory_value,
        "recent_sales": recent_sales,
        "today_sales": today_sales,
    }

    return render(
        request,
        "inventory/dashboard.html",
        context
    )


# ==================================================
# PRODUCTS
# ==================================================

@login_required
@role_required("ADMIN", "OWNER", "STAFF")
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
        "user_role": get_user_role(request.user),
    })


@login_required
@role_required("ADMIN", "OWNER")
def product_create(request):

    form = ProductForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Product added successfully."
        )

        return redirect("inventory:product_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Add Product",
        "back_url": "inventory:product_list",
    })


@login_required
@role_required("ADMIN", "OWNER")
def product_edit(request, pk):

    product = get_object_or_404(
        Product,
        pk=pk
    )

    form = ProductForm(
        request.POST or None,
        instance=product
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Product updated successfully."
        )

        return redirect("inventory:product_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Edit Product",
        "back_url": "inventory:product_list",
    })


@login_required
@role_required("ADMIN")
def product_delete(request, pk):

    product = get_object_or_404(
        Product,
        pk=pk
    )

    if request.method == "POST":

        try:
            product.delete()

            messages.success(
                request,
                "Product deleted successfully."
            )

        except Exception as e:

            print("PRODUCT DELETE ERROR:", repr(e))

            messages.error(
                request,
                "This product cannot be deleted because it may be used in sales."
            )

    return redirect("inventory:product_list")


# ==================================================
# CATEGORIES
# ==================================================

@login_required
@role_required("ADMIN", "OWNER", "STAFF")
def category_list(request):

    categories = Category.objects.annotate(
        product_count=Count("products")
    ).order_by("category_name")

    return render(request, "inventory/category_list.html", {
        "categories": categories,
        "user_role": get_user_role(request.user),
    })


@login_required
@role_required("ADMIN", "OWNER")
def category_create(request):

    form = CategoryForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Category added successfully."
        )

        return redirect("inventory:category_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Add Category",
        "back_url": "inventory:category_list",
    })


@login_required
@role_required("ADMIN", "OWNER")
def category_edit(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk
    )

    form = CategoryForm(
        request.POST or None,
        instance=category
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Category updated successfully."
        )

        return redirect("inventory:category_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Edit Category",
        "back_url": "inventory:category_list",
    })


@login_required
@role_required("ADMIN")
def category_delete(request, pk):

    category = get_object_or_404(
        Category,
        pk=pk
    )

    if request.method == "POST":

        try:
            category.delete()

            messages.success(
                request,
                "Category deleted successfully."
            )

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
@role_required("ADMIN", "OWNER", "STAFF")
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
        "user_role": get_user_role(request.user),
    })


# ==================================================
# CUSTOMERS
# ==================================================

@login_required
@role_required("ADMIN", "OWNER", "STAFF")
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
        "user_role": get_user_role(request.user),
    })


@login_required
@role_required("ADMIN", "OWNER", "STAFF")
def customer_create(request):

    form = CustomerForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Customer added successfully."
        )

        return redirect("inventory:customer_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Add Customer",
        "back_url": "inventory:customer_list",
    })


@login_required
@role_required("ADMIN", "OWNER", "STAFF")
def customer_edit(request, pk):

    customer = get_object_or_404(
        Customer,
        pk=pk
    )

    form = CustomerForm(
        request.POST or None,
        instance=customer
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Customer updated successfully."
        )

        return redirect("inventory:customer_list")

    return render(request, "inventory/form.html", {
        "form": form,
        "title": "Edit Customer",
        "back_url": "inventory:customer_list",
    })


@login_required
@role_required("ADMIN", "OWNER")
def customer_delete(request, pk):

    customer = get_object_or_404(
        Customer,
        pk=pk
    )

    if request.method == "POST":

        customer.delete()

        messages.success(
            request,
            "Customer deleted successfully."
        )

    return redirect("inventory:customer_list")


# ==================================================
# SALES
# ==================================================

@login_required
@role_required("ADMIN", "OWNER", "STAFF")
def sales_list(request):

    role = get_user_role(request.user)

    sales = Sale.objects.select_related(
        "customer",
        "user"
    ).order_by("-sale_date")

    # Staff can only view their own sales.
    if role == "STAFF":

        sales = sales.filter(
            user=request.user
        )

    return render(request, "inventory/sales_list.html", {
        "sales": sales,
        "user_role": role,
    })


@login_required
@role_required("ADMIN", "OWNER", "STAFF")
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

                customer = None

                if customer_id:
                    customer = Customer.objects.get(
                        pk=customer_id
                    )

                sale_lines = []
                total_amount = Decimal("0.00")

                # Track cumulative quantities for duplicate product rows.
                requested_quantities = {}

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

                    requested_quantities[product.pk] = (
                        requested_quantities.get(product.pk, 0)
                        + quantity
                    )

                    if requested_quantities[product.pk] > product.quantity:

                        raise ValueError(
                            f"Not enough stock for {product.name}. "
                            f"Available quantity: {product.quantity}."
                        )

                    line_total = product.unit_price * quantity

                    total_amount += line_total

                    sale_lines.append(
                        (product, quantity)
                    )

                # Create the sale.
                sale = Sale.objects.create(
                    user=request.user,
                    customer=customer,
                    total_amount=total_amount,
                )

                # Create sale items and deduct stock.
                for product, quantity in sale_lines:

                    SaleItem.objects.create(
                        sale=sale,
                        product=product,
                        quantity=quantity,
                        unit_price=product.unit_price,
                    )

                # Deduct the total quantity once per product.
                for product_id, total_quantity in requested_quantities.items():

                    product = Product.objects.get(
                        pk=product_id
                    )

                    product.quantity -= total_quantity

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
@role_required("ADMIN", "OWNER", "STAFF")
def sale_detail(request, pk):

    sale = get_object_or_404(
        Sale.objects.select_related(
            "customer",
            "user"
        ),
        pk=pk
    )

    role = get_user_role(request.user)

    # Staff cannot open another user's sale.
    if role == "STAFF" and sale.user_id != request.user.id:

        raise PermissionDenied(
            "You cannot access another user's sale."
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
@role_required("ADMIN", "OWNER")
def reports(request):

    today = timezone.localdate()

    today_sales = Sale.objects.filter(
        sale_date__date=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    monthly_sales = Sale.objects.filter(
        sale_date__year=today.year,
        sale_date__month=today.month
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    total_revenue = Sale.objects.aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0.00")

    total_transactions = Sale.objects.count()

    low_stock_count = Product.objects.filter(
        quantity__lte=F("reorder_level")
    ).count()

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