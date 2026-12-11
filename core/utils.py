from django.shortcuts import redirect
from django.contrib import messages

def get_business(request):
    """
    Returns the business of the currently logged-in user.
    If Super Admin, might return None (meaning all access) or a selected business from session.
    """
    if not request.user.is_authenticated:
        return None
        
    if not hasattr(request.user, 'profile'):
        return None
        
    user_business = request.user.profile.business
    if user_business and not user_business.parent_business_id:
        active_branch_id = request.session.get('active_branch_id')
        if active_branch_id:
            from core.models import Business
            branch = Business.objects.filter(id=active_branch_id, parent_business=user_business).first()
            if branch:
                return branch
    return user_business

def filter_by_business(queryset, request):
    """
    Filters a queryset by the user's business.
    If the user is a SUPER_ADMIN, it returns all.
    """
    business = get_business(request)
    if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role == 'SUPER_ADMIN'):
        # Check if a specific business is selected via GET/SESSION if needed.
        business_id = request.GET.get('business_id') or request.session.get('view_business_id')
        if business_id:
            return queryset.filter(business_id=business_id)
        return queryset
        
    if business:
        return queryset.filter(business=business)
    else:
        # User has no business assigned, restrict view
        return queryset.none()


def is_inter_state_gst(business, party_gstin=None, force_igst=None):
    """Return True for inter-state IGST based on GSTIN state prefix (first 2 digits) or explicit flag."""
    if force_igst is not None:
        return bool(force_igst)
    biz_gstin = (getattr(business, 'gstin', '') or '').strip().upper()
    p_gstin = (party_gstin or '').strip().upper()
    if len(biz_gstin) >= 2 and len(p_gstin) >= 2 and biz_gstin[:2].isdigit() and p_gstin[:2].isdigit():
        return biz_gstin[:2] != p_gstin[:2]
    return False


def split_gst_components(business, total_gst, party_gstin=None, force_igst=None):
    """Split total GST into (cgst, sgst, igst, is_igst) for intra-state vs inter-state."""
    total_gst = round(float(total_gst or 0.0), 2)
    inter_state = is_inter_state_gst(business, party_gstin=party_gstin, force_igst=force_igst)
    if total_gst <= 0:
        return 0.0, 0.0, 0.0, inter_state
    if inter_state:
        return 0.0, 0.0, total_gst, True
    cgst = round(total_gst / 2.0, 2)
    sgst = round(total_gst - cgst, 2)
    return cgst, sgst, 0.0, False
