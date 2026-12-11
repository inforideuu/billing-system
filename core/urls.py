from django.urls import path
from . import views

urlpatterns = [
    path('', views.homepage, name='homepage'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('reports/', views.reports, name='reports'),
    path('reports/summary/', views.reports_summary, name='reports_summary'),
    path('reports/tax-profit/', views.reports_tax_profit, name='reports_tax_profit'),
    path('reports/gst-returns/', views.gst_returns, name='gst_returns'),
    
    # Super Admin URLs
    path('super-admin/', views.super_admin_dashboard, name='super_admin_dashboard'),
    path('super-admin/toggle-subscription/<int:business_id>/', views.toggle_subscription, name='toggle_subscription'),
    path('super-admin/add-business/', views.add_business_admin, name='add_business_admin'),
    path('super-admin/business/edit/<int:business_id>/', views.edit_business_admin, name='edit_business_admin'),
    path('super-admin/business/delete/<int:business_id>/', views.delete_business, name='delete_business'),
    path('super-admin/plans/', views.super_admin_plans, name='super_admin_plans'),
    path('super-admin/plans/add/', views.add_plan, name='add_plan'),
    path('super-admin/plans/edit/<int:plan_id>/', views.edit_plan, name='edit_plan'),
    path('super-admin/plans/delete/<int:plan_id>/', views.delete_plan, name='delete_plan'),
    path('super-admin/payment/approve/<int:payment_id>/', views.approve_upi_payment, name='approve_upi_payment'),
    path('super-admin/payment/reject/<int:payment_id>/', views.reject_upi_payment, name='reject_upi_payment'),
    path('super-admin/payment/delete/<int:payment_id>/', views.delete_payment, name='delete_payment'),
    path('super-admin/coupons/add/', views.add_coupon, name='add_coupon'),
    path('super-admin/coupons/toggle/<int:coupon_id>/', views.toggle_coupon_availability, name='toggle_coupon_availability'),
    path('super-admin/coupons/delete/<int:coupon_id>/', views.delete_coupon, name='delete_coupon'),
    
    # Admin URLs
    path('store/cashiers/', views.manage_cashiers, name='manage_cashiers'),
    path('store/cashiers/add/', views.add_cashier, name='add_cashier'),
    path('store/cashiers/edit/<int:cashier_id>/', views.edit_cashier, name='edit_cashier'),
    path('store/cashiers/delete/<int:cashier_id>/', views.delete_cashier, name='delete_cashier'),
    path('subscription/purchase/', views.subscription_purchase, name='subscription_purchase'),
    path('subscription/validate-coupon/', views.validate_subscription_coupon, name='validate_subscription_coupon'),
    path('subscription/checkout/<int:plan_id>/', views.subscription_checkout, name='subscription_checkout'),
    path('subscription/payment-callback/', views.payment_callback, name='payment_callback'),
    path('subscription/expired/', views.subscription_expired, name='subscription_expired'),

    # Multi-Branch Management (Premium Plus)
    path('branches/', views.branches_dashboard, name='branches_dashboard'),
    path('branches/create/', views.create_sub_branch, name='create_sub_branch'),
    path('branches/switch/<int:branch_id>/', views.switch_branch, name='switch_branch'),
    path('branches/delete/<int:branch_id>/', views.delete_sub_branch, name='delete_sub_branch'),
    
    # Demo Request URLs
    path('request-demo/', views.request_demo, name='request_demo'),
    path('super-admin/demo-requests/', views.super_admin_demo_requests, name='super_admin_demo_requests'),
    path('super-admin/demo-requests/approve/<int:request_id>/', views.approve_demo_request, name='approve_demo_request'),
    path('super-admin/demo-requests/reject/<int:request_id>/', views.reject_demo_request, name='reject_demo_request'),
    path('super-admin/demo-requests/delete/<int:request_id>/', views.delete_demo_request, name='delete_demo_request'),

    # Security Settings & Password Recovery
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('api/security-settings/', views.security_settings, name='security_settings'),
]

