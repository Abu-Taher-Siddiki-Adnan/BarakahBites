from .models import ExpiryAlert

def alerts_context(request):
    context = {}
    if request.user.is_authenticated:
        # Only count unread alerts that are still relevant
        unread_alerts = ExpiryAlert.objects.filter(
            user=request.user,
            is_read=False
        ).select_related('inventory_item')
        
        # Filter out alerts for items that no longer exist or are wasted
        valid_alerts = [
            alert for alert in unread_alerts 
            if hasattr(alert, 'inventory_item') and 
            alert.inventory_item and 
            not alert.inventory_item.was_wasted
        ]
        
        context['unread_alerts_count'] = len(valid_alerts)
    else:
        context['unread_alerts_count'] = 0
    return context