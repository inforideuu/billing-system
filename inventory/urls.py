from django.urls import path
from . import views

urlpatterns = [
    path('', views.product_list, name='inventory_list'),
    path('add/', views.add_product, name='add_product'),
    path('edit/<int:product_id>/', views.edit_product, name='edit_product'),
    path('delete/<int:product_id>/', views.delete_product, name='delete_product'),
    path('purchase/add/', views.add_purchase, name='add_purchase'),
    path('purchase/edit/<int:purchase_id>/', views.edit_purchase, name='edit_purchase'),
    path('purchase/delete/<int:purchase_id>/', views.delete_purchase, name='delete_purchase'),
    path('debit-note/add/', views.add_debit_note, name='add_debit_note'),
    path('debit-note/<int:pk>/', views.view_debit_note, name='view_debit_note'),
    path('debit-note/issue/<int:note_id>/', views.issue_debit_note, name='issue_debit_note'),
    path('debit-note/cancel/<int:note_id>/', views.cancel_debit_note, name='cancel_debit_note'),
    path('debit-note/delete/<int:note_id>/', views.delete_debit_note, name='delete_debit_note'),
    path('supplier/add/', views.add_supplier, name='add_supplier'),
    path('export/', views.export_inventory, name='export_inventory'),
]
