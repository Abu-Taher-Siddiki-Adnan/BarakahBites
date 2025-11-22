import json
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Q, Sum
from django.db import models
from .models import Inventory, ExpiryAlert, WastePrediction, CustomUser
from .recipe_suggestions import RecipeSuggestionService

class IntelligentAlertService:
    """AI-powered expiration alerts and waste prediction service"""
    
    @staticmethod
    def check_expiry_alerts(user):
        """
        Check for expiring items and create alerts with AI suggestions
        """
        if not user.receive_expiry_alerts:
            return []
        
        alert_days = user.alert_days_before
        threshold_date = timezone.now().date() + timedelta(days=alert_days)
        
        # Find items expiring soon
        expiring_items = Inventory.objects.filter(
            user=user,
            expiry_date__lte=threshold_date,
            expiry_date__gte=timezone.now().date(),  # Not expired yet
            was_wasted=False
        ).select_related('food_item').order_by('food_item', 'expiry_date')
        
        # Group by food item to avoid duplicate alerts
        items_by_food = {}
        for item in expiring_items:
            food_id = item.food_item.id
            if food_id not in items_by_food:
                items_by_food[food_id] = []
            items_by_food[food_id].append(item)
        
        alerts_created = []
        for food_id, items in items_by_food.items():
            # Use the item with earliest expiry date
            earliest_item = min(items, key=lambda x: x.expiry_date)
            
            # Check if alert already exists for this food item
            existing_alert = ExpiryAlert.objects.filter(
                user=user,
                inventory_item__food_item_id=food_id,
                alert_type='expiry',
                is_read=False
            ).exists()
            
            if not existing_alert:
                # Generate AI-powered alert with recipe suggestions
                alert = IntelligentAlertService.create_expiry_alert(user, earliest_item)
                alerts_created.append(alert)
        
        return alerts_created
    
    @staticmethod
    def create_expiry_alert(user, inventory_item):
        """
        Create an intelligent expiry alert with recipe suggestions
        """
        days_until_expiry = inventory_item.days_until_expiry
        
        # Generate AI suggestions
        recipe_suggestions = RecipeSuggestionService.generate_recipes_for_item(
            user, inventory_item
        )
        
        # Get all quantities of this food item
        all_quantities = Inventory.objects.filter(
            user=user,
            food_item=inventory_item.food_item,
            was_wasted=False,
            expiry_date__gte=timezone.now().date()
        ).aggregate(total_quantity=models.Sum('quantity'))
        
        total_quantity = all_quantities['total_quantity'] or inventory_item.quantity
        
        # Create alert message based on urgency
        if days_until_expiry <= 1:
            title = f"🚨 {inventory_item.food_item.name} expires tomorrow!"
            message = f"Your {inventory_item.food_item.name} (Qty: {total_quantity}) expires in 1 day. Use it soon to avoid waste!"
        elif days_until_expiry <= 3:
            title = f"⚠️ {inventory_item.food_item.name} expires in {days_until_expiry} days"
            message = f"Your {inventory_item.food_item.name} (Qty: {total_quantity}) will expire in {days_until_expiry} days."
        else:
            title = f"📅 {inventory_item.food_item.name} expires in {days_until_expiry} days"
            message = f"Your {inventory_item.food_item.name} (Qty: {total_quantity}) will expire on {inventory_item.expiry_date}."
        
        # Add recipe suggestions to message
        if recipe_suggestions:
            message += f"\n\n🍳 Recipe suggestions available!"
        
        alert = ExpiryAlert.objects.create(
            user=user,
            inventory_item=inventory_item,
            alert_type='expiry',
            title=title,
            message=message,
            recipe_suggestions=recipe_suggestions
        )
        
        return alert
    
    @staticmethod
    def predict_waste_risk(user):
        """
        Predict which items are at risk of being wasted based on consumption patterns
        """
        try:
            # Get user's current inventory
            inventory_items = Inventory.objects.filter(
                user=user,
                was_wasted=False,
                expiry_date__isnull=False
            ).select_related('food_item')
            
            if not inventory_items:
                return None
            
            high_risk_items = []
            
            for item in inventory_items:
                risk_score = IntelligentAlertService.calculate_waste_risk(item)
                
                # Consider items high risk if score > 0.6 and expiring within 5 days
                if risk_score > 0.6 and item.days_until_expiry <= 5:
                    high_risk_items.append({
                        'item': item,
                        'risk_score': risk_score,
                        'reason': IntelligentAlertService.get_waste_reason(item, risk_score)
                    })
            
            # Create waste prediction record if we have high-risk items
            if high_risk_items:
                prediction = WastePrediction.objects.create(
                    user=user,
                    predicted_waste_items=[
                        {
                            'name': risk_item['item'].food_item.name,
                            'quantity': float(risk_item['item'].quantity),
                            'expiry_date': risk_item['item'].expiry_date.isoformat(),
                            'risk_score': risk_item['risk_score']
                        }
                        for risk_item in high_risk_items
                    ],
                    prediction_confidence=max([item['risk_score'] for item in high_risk_items]),
                    predicted_date=timezone.now().date() + timedelta(days=3),
                    reason="; ".join([item['reason'] for item in high_risk_items])
                )
                
                # Create individual alerts for high-risk items
                for risk_item in high_risk_items:
                    IntelligentAlertService.create_waste_alert(user, risk_item)
                
                return prediction
            
            return None
            
        except Exception as e:
            print(f"Waste prediction error: {e}")
            return None
    
    @staticmethod
    def calculate_waste_risk(inventory_item):
        """
        Calculate waste risk score for an item (0-1)
        """
        risk_score = 0.0
        
        # Factor 1: Days until expiry (40% weight)
        if inventory_item.expiry_date:
            days_until_expiry = inventory_item.days_until_expiry
            if days_until_expiry <= 0:
                risk_score += 0.4  # Already expired
            elif days_until_expiry <= 1:
                risk_score += 0.4
            elif days_until_expiry <= 3:
                risk_score += 0.3
            elif days_until_expiry <= 5:
                risk_score += 0.2
            elif days_until_expiry <= 7:
                risk_score += 0.1
        
        # Factor 2: Quantity (30% weight)
        # Large quantities are harder to consume quickly
        quantity = float(inventory_item.quantity)
        if quantity > 10:
            risk_score += 0.3
        elif quantity > 5:
            risk_score += 0.2
        elif quantity > 2:
            risk_score += 0.1
        
        # Factor 3: Consumption history (30% weight)
        # Check if similar items were wasted before
        similar_wasted = Inventory.objects.filter(
            user=inventory_item.user,
            food_item=inventory_item.food_item,
            was_wasted=True
        ).count()
        
        if similar_wasted > 0:
            risk_score += min(0.3, similar_wasted * 0.1)
        
        return min(risk_score, 1.0)  # Cap at 1.0
    
    @staticmethod
    def get_waste_reason(inventory_item, risk_score):
        """
        Generate AI-style reason for waste risk
        """
        reasons = []
        
        days_until_expiry = inventory_item.days_until_expiry
        
        if days_until_expiry <= 1:
            reasons.append("Expires tomorrow")
        elif days_until_expiry <= 3:
            reasons.append(f"Expires in {days_until_expiry} days")
        
        quantity = float(inventory_item.quantity)
        if quantity > 5:
            reasons.append(f"Large quantity ({quantity}) may be hard to consume quickly")
        
        # Add category-specific reasons
        category = inventory_item.food_item.category
        if category in ['fruit', 'vegetable']:
            reasons.append("Perishable items spoil quickly")
        elif category == 'dairy':
            reasons.append("Dairy products have short shelf life")
        elif category == 'meat':
            reasons.append("Meat requires prompt consumption")
        
        # Add consumption pattern reason if available
        similar_wasted = Inventory.objects.filter(
            user=inventory_item.user,
            food_item=inventory_item.food_item,
            was_wasted=True
        ).count()
        
        if similar_wasted > 0:
            reasons.append(f"Similar items wasted {similar_wasted} time(s) before")
        
        return "; ".join(reasons) if reasons else "Based on consumption patterns"
    
    @staticmethod
    def create_waste_alert(user, risk_item):
        """
        Create waste prediction alert
        """
        item = risk_item['item']
        
        # Check if alert already exists
        existing_alert = ExpiryAlert.objects.filter(
            user=user,
            inventory_item=item,
            alert_type='waste',
            is_read=False
        ).exists()
        
        if existing_alert:
            return None
        
        # Generate recipe suggestions
        recipe_suggestions = RecipeSuggestionService.generate_recipes_for_item(user, item)
        
        alert = ExpiryAlert.objects.create(
            user=user,
            inventory_item=item,
            alert_type='waste',
            title=f"🔮 High waste risk: {item.food_item.name}",
            message=f"{item.food_item.name} has {risk_item['risk_score']*100:.0f}% risk of being wasted. {risk_item['reason']}",
            recipe_suggestions=recipe_suggestions
        )
        
        return alert
    
    @staticmethod
    def cleanup_old_alerts(user):
        """
        Clean up old alerts for items that are no longer relevant
        """
        # Mark alerts as read for items that are wasted or no longer exist
        expired_alerts = ExpiryAlert.objects.filter(
            user=user,
            is_read=False
        ).select_related('inventory_item')
        
        for alert in expired_alerts:
            if (not hasattr(alert, 'inventory_item') or 
                alert.inventory_item is None or 
                alert.inventory_item.was_wasted or
                (alert.inventory_item.expiry_date and 
                 alert.inventory_item.expiry_date < timezone.now().date())):
                alert.is_read = True
                alert.save()
    
    @staticmethod
    def get_user_alerts(user, unread_only=True):
        """
        Get all alerts for a user
        """
        queryset = ExpiryAlert.objects.filter(user=user).select_related(
            'inventory_item', 'inventory_item__food_item'
        ).order_by('-created_at')
        
        if unread_only:
            queryset = queryset.filter(is_read=False)
        
        return queryset
    
    @staticmethod
    def mark_alerts_read(user, alert_ids=None):
        """
        Mark alerts as read
        """
        if alert_ids:
            ExpiryAlert.objects.filter(user=user, id__in=alert_ids).update(is_read=True)
        else:
            ExpiryAlert.objects.filter(user=user, is_read=False).update(is_read=True)