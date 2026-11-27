from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models
from .models import Product, Category, Customer, Sale


def login_view(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')

        messages.error(request, 'Invalid username or password.')

    return render(request, 'inventory/login.html')


@login_required(login_url='login')
def dashboard(request):

    context = {
        'total_products': Product.objects.count(),
        'total_categories': Category.objects.count(),
        'total_customers': Customer.objects.count(),
        'total_sales': Sale.objects.count(),
        'low_stock_products': Product.objects.filter(
            quantity__lte=models.F('reorder_level')
        ),
        'recent_sales': Sale.objects.order_by('-sale_date')[:5],
    }

    return render(request, 'inventory/dashboard.html', context)


def logout_view(request):
    logout(request)
    return redirect('login')