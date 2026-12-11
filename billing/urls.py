from django.urls import path
from . import views

urlpatterns = [
    path('', views.pos, name='pos_billing'),
    path('customers/', views.customer_list, name='customer_list'),
    path('customers/add/', views.add_customer, name='add_customer'),
    path('customers/edit/<int:pk>/', views.edit_customer, name='edit_customer'),
    path('customers/delete/<int:pk>/', views.delete_customer, name='delete_customer'),
    path('customers/<int:pk>/invoices/', views.customer_invoices_api, name='customer_invoices_api'),
    path('sales/', views.sales_history, name='sales_history'),
    path('process/', views.process_payment, name='process_payment'),
    path('invoice/<int:pk>/', views.view_invoice, name='view_invoice'),
    path('invoice/<int:pk>/einvoice-json/', views.download_einvoice_json, name='download_einvoice_json'),
    path('invoice/<int:pk>/einvoice-generate/', views.generate_einvoice_api, name='generate_einvoice_api'),
    path('invoice/<int:pk>/einvoice-irn/', views.save_einvoice_irn, name='save_einvoice_irn'),
    path('invoice/<int:pk>/einvoice-cancel/', views.cancel_einvoice, name='cancel_einvoice'),
    path('invoice/<int:pk>/items-api/', views.invoice_items_api, name='invoice_items_api'),
    path('invoice/<int:pk>/email/', views.send_invoice_email, name='send_invoice_email'),
    path('credit-note/add/', views.add_credit_note, name='add_credit_note'),
    path('credit-note/<int:pk>/', views.view_credit_note, name='view_credit_note'),
    path('credit-note/issue/<int:note_id>/', views.issue_credit_note, name='issue_credit_note'),
    path('credit-note/cancel/<int:note_id>/', views.cancel_credit_note, name='cancel_credit_note'),
    path('credit-note/delete/<int:note_id>/', views.delete_credit_note, name='delete_credit_note'),

    # Quotations
    path('quotations/', views.quotation_list, name='quotation_list'),
    path('quotations/create/', views.create_quotation, name='create_quotation'),
    path('quotation/<int:pk>/', views.view_quotation, name='view_quotation'),
    path('quotation/<int:pk>/convert/', views.convert_quotation_to_invoice, name='convert_quotation_to_invoice'),
    path('quotation/<int:pk>/update-validity/', views.update_quotation_validity, name='update_quotation_validity'),
    path('quotation/<int:pk>/delete/', views.delete_quotation, name='delete_quotation'),
    
    # Festival Offer Management
    path('festival-offers/', views.manage_festival_offers, name='manage_festival_offers'),
    path('festival-offers/add/', views.add_festival_offer, name='add_festival_offer'),
    path('festival-offers/delete/<int:pk>/', views.delete_festival_offer, name='delete_festival_offer'),
]
