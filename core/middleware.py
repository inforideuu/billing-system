from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse
from django.utils import timezone

class BusinessStatusMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            # Skip check for Super Admins explicitly
            if hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN':
                return self.get_response(request)
            
            # Check if user has a profile and business
            if hasattr(request.user, 'profile') and request.user.profile.business:
                business = request.user.profile.business
                root_biz = business.parent_business if business.parent_business_id else business
                
                # Check if explicitly blocked by Super Admin (sub-branches inherit from head branch)
                if not root_biz.is_subscription_active or not business.is_subscription_active:
                    allowed_names = ['logout', 'login', 'subscription_expired']
                    allowed_paths = []
                    for name in allowed_names:
                        try:
                            allowed_paths.append(reverse(name))
                        except Exception:
                            pass
                    allowed_paths.extend(['/accounts/logout/', '/accounts/login/', '/api/security-settings/'])
                    if (
                        request.path not in allowed_paths
                        and not request.path.startswith('/admin/')
                        and not request.path.startswith('/intelligence/chat/')
                        and not request.path.startswith('/intelligence/api/notifications/')
                    ):
                        return redirect('subscription_expired')
                    return self.get_response(request)

                # Check expiration dynamically on root/head business
                is_expired = False
                if root_biz.subscription_end_date and root_biz.subscription_end_date < timezone.now():
                    is_expired = True
                    if root_biz.subscription_plan is not None:
                        root_biz.subscription_plan = None
                        root_biz.is_subscription_active = False
                        root_biz.save()
                
                has_no_plan = not root_biz.subscription_plan or is_expired
                
                if has_no_plan:
                    # Allow access to logout, login, and subscription renewal URLs
                    allowed_names = [
                        'logout', 'login', 
                        'subscription_purchase', 
                        'subscription_checkout', 
                        'validate_subscription_coupon',
                        'payment_callback', 
                        'subscription_expired'
                    ]
                    allowed_paths = []
                    for name in allowed_names:
                        try:
                            allowed_paths.append(reverse(name))
                        except Exception:
                            pass
                    
                    # Add standard django logout paths & interactive APIs just in case
                    allowed_paths.extend(['/accounts/logout/', '/accounts/login/', '/subscription/payment-callback/', '/subscription/validate-coupon/', '/api/security-settings/'])
                    
                    if (
                        request.path not in allowed_paths
                        and not request.path.startswith('/admin/')
                        and not request.path.startswith('/subscription/checkout/')
                        and not request.path.startswith('/intelligence/chat/')
                        and not request.path.startswith('/intelligence/api/notifications/')
                    ):
                        user_role = getattr(request.user.profile, 'role', '')
                        if user_role == 'ADMIN':
                            return redirect('subscription_purchase')
                        else:
                            return redirect('subscription_expired')
        
        return self.get_response(request)
