import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth import logout as auth_logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Count, Sum, Q, Min
from django.http import JsonResponse
from datetime import timedelta 
from decimal import Decimal
from .models import FoodItem, UserFoodLog, Inventory, Resource, ImageUpload, ProcessedFoodItem, ExpiryAlert, WastePrediction, WastePrevention, HouseholdMember
from .forms import CustomUserCreationForm, FoodLogForm, InventoryForm, ImageUploadForm, CustomUserChangeForm, HouseholdMemberForm
from .services import AIService
from .alerts_service import IntelligentAlertService
from .recipe_suggestions import RecipeSuggestionService
from django.core.exceptions import ValidationError
from .Services.meal_planner import MealPlanService
from django.http import HttpResponse


def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'home.html')

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'register.html', {'form': form})

def custom_logout(request):
    auth_logout(request)
    return redirect('home')

@login_required
def dashboard(request):

    # Get user data for dashboard
    inventory_items = Inventory.objects.filter(user=request.user)
    inventory_count = inventory_items.count()
    
    # Today's logs
    today = timezone.now().date()
    today_logs = UserFoodLog.objects.filter(user=request.user, date_consumed=today)
    today_logs_count = today_logs.count()
    
    # Expiring soon items (within 3 days)
    three_days_from_now = today + timedelta(days=3)
    expiring_soon = inventory_items.filter(expiry_date__lte=three_days_from_now).count()
    
    # Total food items logged this week
    week_start = today - timedelta(days=today.weekday())
    weekly_logs_count = UserFoodLog.objects.filter(
        user=request.user, 
        date_consumed__gte=week_start
    ).count()
    
    # Inventory value
    total_inventory_value = 0
    for item in inventory_items:
        total_inventory_value += float(item.quantity) * float(item.food_item.cost_per_unit)
    
    # Category-based consumption (last 7 days)
    week_ago = today - timedelta(days=7)
    recent_categories = UserFoodLog.objects.filter(
        user=request.user,
        date_consumed__gte=week_ago
    ).values('food_item__category').annotate(
        total=Count('id')
    ).order_by('-total')[:5]
    
    # Calculate percentages for progress bars
    if recent_categories:
        max_count = max([cat['total'] for cat in recent_categories])
        for category in recent_categories:
            category['percentage'] = (category['total'] / max_count) * 100 if max_count > 0 else 0
    
    # Enhanced recommendation logic with reasons
    recommended_resources_with_reasons = []
    
    # Rule 1: If user has expiring items, suggest storage tips
    if expiring_soon > 0:
        storage_tips = Resource.objects.filter(category='storage_tips')[:2]
        for tip in storage_tips:
            recommended_resources_with_reasons.append({
                'resource': tip,
                'reason': f'You have {expiring_soon} items expiring soon'
            })
    
    # Rule 2: Based on most consumed categories
    for category_data in recent_categories:
        category = category_data['food_item__category']
        count = category_data['total']
        category_resources = Resource.objects.filter(category=category)[:1]
        for resource in category_resources:
            recommended_resources_with_reasons.append({
                'resource': resource,
                'reason': f'You frequently consume {category} items ({count} times this week)'
            })
    
    # Rule 3: Budget tips if user has budget set
    if request.user.budget_range > 0:
        budget_tips = Resource.objects.filter(category='budget_tips')[:1]
        for tip in budget_tips:
            recommended_resources_with_reasons.append({
                'resource': tip,
                'reason': f'Based on your budget preferences'
            })
    
    # Rule 4: Default recommendations
    if len(recommended_resources_with_reasons) < 3:
        default_resources = Resource.objects.filter(category__in=['waste_reduction', 'nutrition'])[:3]
        for resource in default_resources:
            if len(recommended_resources_with_reasons) < 3:
                recommended_resources_with_reasons.append({
                    'resource': resource,
                    'reason': 'General sustainable practice tips'
                })
    
    # Remove duplicates
    seen_ids = set()
    unique_recommendations = []
    for rec in recommended_resources_with_reasons:
        if rec['resource'].id not in seen_ids:
            seen_ids.add(rec['resource'].id)
            unique_recommendations.append(rec)
    
    context = {
        'inventory_count': inventory_count,
        'today_logs_count': today_logs_count,
        'weekly_logs_count': weekly_logs_count,
        'expiring_soon': expiring_soon,
        'total_inventory_value': total_inventory_value,
        'recent_categories': recent_categories,
        'recommended_resources': unique_recommendations[:3],
    }
    return render(request, 'dashboard.html', context)

@login_required
def food_log(request):
    if request.method == 'POST':
        form = FoodLogForm(request.POST)
        if form.is_valid():
            try:
                food_log = form.save(commit=False)
                food_log.user = request.user
                
                # Check if the food item exists in inventory with sufficient quantity
                available_items = Inventory.objects.filter(
                    user=request.user,
                    food_item=food_log.food_item,
                    was_wasted=False,
                    quantity__gt=0
                ).order_by('expiry_date')  # Use oldest items first (FIFO)
                
                total_available = sum(float(item.quantity) for item in available_items)
                
                if total_available < float(food_log.quantity):
                    messages.error(
                        request, 
                        f"Not enough {food_log.food_item.name} in inventory. "
                        f"Available: {total_available}, Requested: {food_log.quantity}"
                    )
                    return redirect('food_log')
                
                # Consume from inventory using FIFO (oldest first)
                remaining_quantity = float(food_log.quantity)
                consumed_items = []
                
                for inventory_item in available_items:
                    if remaining_quantity <= 0:
                        break
                    
                    available_qty = float(inventory_item.quantity)
                    
                    if available_qty >= remaining_quantity:
                        # Use partial quantity from this inventory item
                        inventory_item.quantity -= remaining_quantity
                        inventory_item.save()
                        
                        # Add to consumption record
                        consumed_items.append(f"{remaining_quantity} from batch expiring {inventory_item.expiry_date}")
                        remaining_quantity = 0
                    else:
                        # Use entire quantity from this inventory item
                        remaining_quantity -= available_qty
                        consumed_items.append(f"{available_qty} from batch expiring {inventory_item.expiry_date}")
                        inventory_item.delete()  # Remove item as quantity becomes zero
                
                # Save the food log with consumption details
                if consumed_items:
                    food_log.notes = f"Consumed: {', '.join(consumed_items)}. {food_log.notes}".strip()
                food_log.save()
                
                messages.success(
                    request, 
                    f"Successfully logged consumption of {food_log.quantity} {food_log.food_item.name}"
                )
                return redirect('food_log')
                
            except Exception as e:
                messages.error(request, f"Error logging consumption: {str(e)}")
    else:
        form = FoodLogForm()
    
    food_logs = UserFoodLog.objects.filter(user=request.user).select_related('food_item').order_by('-date_consumed')
    
    return render(request, 'food_log.html', {
        'form': form, 
        'food_logs': food_logs
    })

@login_required
def inventory_list(request):
    if request.method == 'POST':
        form = InventoryForm(request.POST)
        if form.is_valid():
            try:
                inventory_item = form.save(commit=False)
                inventory_item.user = request.user
                
                # Check if item with same food_item and expiry_date already exists
                existing_item = Inventory.objects.filter(
                    user=request.user,
                    food_item=inventory_item.food_item,
                    expiry_date=inventory_item.expiry_date,
                    was_wasted=False
                ).first()
                
                if existing_item:
                    # Update quantity of existing item
                    existing_item.quantity += inventory_item.quantity
                    existing_item.save()
                    messages.success(request, f"Updated quantity of {inventory_item.food_item.name}. New quantity: {existing_item.quantity}")
                else:
                    # Create new inventory item
                    inventory_item.save()
                    messages.success(request, f"Added {inventory_item.food_item.name} to inventory")
                
                return redirect('inventory_list')
                
            except ValidationError as e:
                messages.error(request, f"Error: {e}")
            except Exception as e:
                messages.error(request, f"Error adding item: {str(e)}")
    else:
        form = InventoryForm()
    
    # Get inventory items with same food items grouped by expiry date
    inventory_items = Inventory.objects.filter(
        user=request.user, 
        was_wasted=False
    ).select_related('food_item').order_by('food_item__name', 'expiry_date')
    
    # Calculate total value for each item
    for item in inventory_items:
        # Ensure we multiply Decimal by Decimal to avoid TypeError when quantity is float
        try:
            qty = Decimal(str(item.quantity))
        except Exception:
            qty = Decimal(0)
        try:
            cost = item.food_item.cost_per_unit if isinstance(item.food_item.cost_per_unit, Decimal) else Decimal(str(item.food_item.cost_per_unit))
        except Exception:
            cost = Decimal('0.00')

        item.total_value = qty * cost
    
    # Filtering logic
    category_filter = request.GET.get('category')
    expiry_filter = request.GET.get('expiry')
    
    if category_filter:
        inventory_items = inventory_items.filter(food_item__category=category_filter)
    
    today = timezone.now().date()
    if expiry_filter == 'expiring_soon':
        soon = today + timedelta(days=3)
        inventory_items = inventory_items.filter(expiry_date__lte=soon, expiry_date__gte=today)
    elif expiry_filter == 'expired':
        inventory_items = inventory_items.filter(expiry_date__lt=today)
    elif expiry_filter == 'fresh':
        inventory_items = inventory_items.filter(expiry_date__gt=today + timedelta(days=7))
    
    categories = FoodItem.CATEGORIES
    
    return render(request, 'inventory.html', {
        'form': form, 
        'inventory_items': inventory_items,
        'categories': categories,
        'current_category': category_filter,
        'current_expiry_filter': expiry_filter
    })

@login_required
def delete_inventory_item(request, item_id):
    item = get_object_or_404(Inventory, id=item_id, user=request.user)
    item.delete()
    return redirect('inventory_list')

@login_required
def resources_list(request):
    resources = Resource.objects.all()
    
    # Filtering logic
    category_filter = request.GET.get('category')
    type_filter = request.GET.get('type')
    
    if category_filter:
        resources = resources.filter(category=category_filter)
    
    if type_filter:
        resources = resources.filter(resource_type=type_filter)
    
    return render(request, 'resources.html', {
        'resources': resources,
        'categories': Resource.CATEGORIES,
        'types': Resource.TYPES,
        'current_category': category_filter,
        'current_type': type_filter
    })

@login_required
def profile(request):
    user = request.user
    household_members = HouseholdMember.objects.filter(user=user)
    return render(request, 'profile.html', {
        'user': user,
        'household_members': household_members
    })


@login_required
def edit_profile(request):
    if request.method == 'POST':
        # We'll create a form for editing the profile
        form = CustomUserChangeForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = CustomUserChangeForm(instance=request.user)
    return render(request, 'edit_profile.html', {'form': form})


@login_required
def image_upload(request):
    if request.method == 'POST':
        form = ImageUploadForm(request.POST, request.FILES, user=request.user) 
        if form.is_valid():
            image_upload = form.save(commit=False)
            image_upload.user = request.user
            image_upload.processing_status = 'processing'  # Set status immediately
            image_upload.save()
            
            # Process immediately (remove threading for now)
            try:
                processed_items, error = AIService.process_image_upload(image_upload)
                if error:
                    messages.error(request, f"Processing error: {error}")
                else:
                    messages.success(request, f"Successfully processed {len(processed_items) if processed_items else 0} food items!")
            except Exception as e:
                messages.error(request, f"Processing failed: {str(e)}")
            
            return redirect('image_upload_results', upload_id=image_upload.id)
    else:
        form = ImageUploadForm(user=request.user) 
    
    images = ImageUpload.objects.filter(user=request.user).order_by('-uploaded_at')
    return render(request, 'image_upload.html', {'form': form, 'images': images})

@login_required
def image_upload_results(request, upload_id):
    """Show processing results and allow adding to inventory"""
    image_upload = get_object_or_404(ImageUpload, id=upload_id, user=request.user)
    
    # If still processing, show loading page
    if image_upload.processing_status == 'processing':
        return render(request, 'processing.html', {
            'image_upload': image_upload,
            'refresh_interval': 5  # Refresh every 5 seconds
        })
    
    # If failed, show error
    if image_upload.processing_status == 'failed':
        messages.error(request, "Image processing failed. Please try again with a clearer image.")
        return redirect('image_upload')
    
    processed_items = image_upload.processed_items.all()
    
    if request.method == 'POST':
        # Handle adding selected items to inventory
        selected_items = request.POST.getlist('selected_items')
        quantities = request.POST.getlist('quantities')
        
        added_count = 0
        for i, item_id in enumerate(selected_items):
            try:
                processed_item = get_object_or_404(ProcessedFoodItem, id=item_id, image_upload=image_upload)
                
                # Get or create FoodItem
                food_item, created = FoodItem.objects.get_or_create(
                    name=processed_item.name,
                    defaults={
                        'category': processed_item.category,
                        'typical_expiration_days': processed_item.shelf_life_days,
                        'cost_per_unit': 0.00
                    }
                )
                
                # Calculate expiry date
                expiry_date = timezone.now().date() + timedelta(days=processed_item.shelf_life_days)
                
                # Create inventory item
                quantity = float(quantities[i]) if i < len(quantities) else float(processed_item.quantity)
                inventory_item = Inventory(
                    user=request.user,
                    food_item=food_item,
                    quantity=quantity,
                    expiry_date=expiry_date
                )
                inventory_item.save()
                added_count += 1
            except Exception as e:
                print(f"Error adding item {item_id}: {e}")
        
        if added_count > 0:
            messages.success(request, f"Successfully added {added_count} items to inventory!")
        else:
            messages.warning(request, "No items were added to inventory.")
        
        return redirect('inventory_list')
    
    return render(request, 'image_upload_results.html', {
        'image_upload': image_upload,
        'processed_items': processed_items
    })

@login_required
def process_image_upload(request, upload_id):
    """API endpoint to process an image upload"""
    if request.method == 'POST':
        image_upload = get_object_or_404(ImageUpload, id=upload_id, user=request.user)
        processed_items, error = AIService.process_image_upload(image_upload)
        
        if error:
            return JsonResponse({'status': 'error', 'message': error})
        
        return JsonResponse({
            'status': 'success', 
            'processed_items_count': len(processed_items) if processed_items else 0
        })
    
    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required
def get_processing_status(request, upload_id):
    """API endpoint to check processing status"""
    image_upload = get_object_or_404(ImageUpload, id=upload_id, user=request.user)
    
    return JsonResponse({
        'status': image_upload.processing_status,
        'processed_text': image_upload.processed_text,
        'processed_at': image_upload.processed_at.isoformat() if image_upload.processed_at else None
    })

@login_required
def alerts_dashboard(request):
    """Dashboard for expiry alerts and waste predictions"""
    # Check for new alerts
    IntelligentAlertService.check_expiry_alerts(request.user)
    
    # Safely call waste prediction (if method exists)
    try:
        if hasattr(IntelligentAlertService, 'predict_waste_risk'):
            IntelligentAlertService.predict_waste_risk(request.user)
    except AttributeError:
        print("Waste prediction not implemented yet")
    
    # Clean up old alerts
    try:
        if hasattr(IntelligentAlertService, 'cleanup_old_alerts'):
            IntelligentAlertService.cleanup_old_alerts(request.user)
    except AttributeError:
        print("Cleanup not implemented yet")
    
    # Get all alerts - exclude alerts for wasted items
    alerts = ExpiryAlert.objects.filter(
        user=request.user
    ).select_related('inventory_item', 'inventory_item__food_item').filter(
        Q(inventory_item__isnull=True) | 
        Q(inventory_item__was_wasted=False)
    ).order_by('-created_at')
    
    # Get unread alerts count for context
    unread_alerts_count = alerts.filter(is_read=False).count()
    
    # TODAY'S DATE FOR CALCULATIONS
    today = timezone.now().date()
    
    # 1. EXPIRING SOON ITEMS (within 7 days)
    expiring_items = Inventory.objects.filter(
        user=request.user,
        expiry_date__lte=today + timedelta(days=7),
        expiry_date__gte=today,  # Not expired yet
        was_wasted=False
    ).select_related('food_item').order_by('expiry_date')
    
    # Count for expiring soon
    expiring_count = expiring_items.count()
    
    # 2. CRITICAL ITEMS (expiring within 1-2 days or already expired)
    critical_items_count = Inventory.objects.filter(
        user=request.user,
        expiry_date__lte=today + timedelta(days=2),  # 2 days or less
        was_wasted=False
    ).count()
    
    # 3. WASTE PREVENTED (items that were used before expiry)
    # This could be from WastePrevention model or calculated from food logs
    try:
        # If you have a WastePrevention model
        waste_prevented_count = WastePrevention.objects.filter(
            user=request.user
        ).aggregate(total_items=Sum('items_used'))['total_items'] or 0
        
        # Alternative: Count from food logs with waste prevention notes
        # waste_prevented_count = UserFoodLog.objects.filter(
        #     user=request.user,
        #     notes__icontains='prevent waste'
        # ).count()
        
    except:
        waste_prevented_count = 0
    
    # Alternative simpler approach for waste prevention count
    # Count items that were consumed before expiry (you might need to adjust this logic)
    # waste_prevented_count = UserFoodLog.objects.filter(
    #     user=request.user,
    #     date_consumed__gte=today - timedelta(days=30)  # Last 30 days
    # ).count()
    
    context = {
        'alerts': alerts,
        'unread_alerts_count': unread_alerts_count,
        'expiring_items': expiring_items,  # The actual items for display
        'expiring_count': expiring_count,  # The count for the counter
        'critical_items_count': critical_items_count,
        'waste_prevented_count': waste_prevented_count,
        'waste_predictions': WastePrediction.objects.filter(user=request.user).order_by('-created_at')[:5],
    }
    
    return render(request, 'alerts_dashboard.html', context)

@login_required
def get_recipe_suggestions(request, inventory_id):
    """Get AI recipe suggestions for an item"""
    inventory_item = get_object_or_404(Inventory, id=inventory_id, user=request.user)
    
    recipes = RecipeSuggestionService.generate_recipes_for_item(
        request.user, inventory_item
    )
    
    return JsonResponse({'recipes': recipes})

@login_required
def update_alert_preferences(request):
    """Update user's alert preferences"""
    if request.method == 'POST':
        receive_alerts = request.POST.get('receive_expiry_alerts') == 'on'
        alert_days = int(request.POST.get('alert_days_before', 3))
        
        request.user.receive_expiry_alerts = receive_alerts
        request.user.alert_days_before = alert_days
        request.user.save()
        
        messages.success(request, "Alert preferences updated successfully!")
        return redirect('alerts_dashboard')
    
    return redirect('alerts_dashboard')

@login_required
def comprehensive_recipe(request):
    """Generate comprehensive recipe for multiple selected items"""
    if request.method == 'GET':
        try:
            item_ids = request.GET.get('items', '').split(',')
            cuisine = request.GET.get('cuisine', 'any')
            
            if not item_ids or item_ids[0] == '':
                return JsonResponse({'error': 'No items selected'}, status=400)
            
            # Get inventory items
            inventory_items = Inventory.objects.filter(
                id__in=item_ids,
                user=request.user,
                was_wasted=False
            ).select_related('food_item')
            
            if not inventory_items:
                return JsonResponse({'error': 'No valid items found'}, status=400)
            
            # Use the first item to generate recipes
            base_item = inventory_items[0]
            
            # Generate recipe using the correct service
            from .recipe_suggestions import RecipeSuggestionService
            
            recipes = RecipeSuggestionService.generate_recipes_for_item(
                request.user, base_item, max_recipes=1
            )
            
            if not recipes:
                return JsonResponse({'error': 'No recipes found'}, status=404)
            
            recipe = recipes[0]
            
            # Enhance recipe with selected items info
            enhanced_recipe = {
                'name': recipe['name'],
                'description': recipe['description'],
                'cuisine': recipe['cuisine'],
                'prep_time': recipe['prep_time'],
                'difficulty': recipe['difficulty'],
                'ingredients': recipe['ingredients'],
                'instructions': recipe['instructions'],
                'waste_reduction_score': 100,
                'items_to_buy': [],
                'selected_items_count': len(inventory_items)
            }
            
            return JsonResponse({'recipe': enhanced_recipe})
            
        except Exception as e:
            print(f"Comprehensive recipe error: {e}")
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid method'}, status=405)

@login_required
def use_recipe(request):
    """Use recipe with specific quantities and remove from inventory"""
    if request.method == 'POST':
        try:
            # Parse JSON data from request
            if request.headers.get('Content-Type') == 'application/json':
                data = json.loads(request.body)
                item_ids = data.get('item_ids', [])
            else:
                # Fallback to form data
                item_ids = request.POST.getlist('item_ids')
            
            if not item_ids:
                return JsonResponse({'error': 'No items selected'}, status=400)
            
            processed_count = 0
            used_items_details = []
            
            for item_id in item_ids:
                try:
                    # Get the inventory item
                    inventory_item = Inventory.objects.get(
                        id=item_id,
                        user=request.user,
                        was_wasted=False
                    )
                    
                    # Use the entire quantity of the item
                    quantity_used = float(inventory_item.quantity)
                    
                    # Add to food log
                    food_log = UserFoodLog(
                        user=request.user,
                        food_item=inventory_item.food_item,
                        quantity=quantity_used,
                        date_consumed=timezone.now().date(),
                        notes=f"Used in recipe to prevent waste - {timezone.now().strftime('%Y-%m-%d %H:%M')}"
                    )
                    food_log.save()
                    
                    # Remove the item from inventory (since we're using the entire quantity)
                    inventory_item.delete()
                    
                    processed_count += 1
                    used_items_details.append({
                        'name': inventory_item.food_item.name,
                        'quantity': quantity_used,
                        'unit': getattr(inventory_item.food_item, 'unit', 'units')  # Add unit if available
                    })
                    
                    print(f"Successfully processed {inventory_item.food_item.name} - added to food log and removed from inventory")
                    
                except Inventory.DoesNotExist:
                    print(f"Inventory item {item_id} not found or already deleted")
                    continue
                except Exception as e:
                    print(f"Error processing item {item_id}: {e}")
                    continue
            
            # Create waste prevention record
            if processed_count > 0:
                try:
                    total_quantity_used = sum(item['quantity'] for item in used_items_details)
                    item_names = ', '.join([f"{item['name']} ({item['quantity']})" for item in used_items_details])
                    
                    waste_prevention = WastePrevention.objects.create(
                        user=request.user,
                        items_used=total_quantity_used,
                        reason=f"Used items in recipe to prevent waste. Items: {item_names}"
                    )
                    print(f"Created waste prevention record: {waste_prevention}")
                except Exception as e:
                    print(f"Error creating waste prevention record: {e}")
            
            print(f"Total items processed: {processed_count}")
            
            return JsonResponse({
                'success': True,
                'message': f'Successfully processed {processed_count} items for recipe',
                'processed_count': processed_count,
                'used_items': used_items_details
            })
            
        except Exception as e:
            print(f"Use recipe error: {e}")
            import traceback
            traceback.print_exc()
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid method'}, status=405)


@login_required
def add_household_member(request):
    if request.method == 'POST':
        form = HouseholdMemberForm(request.POST)
        if form.is_valid():
            member = form.save(commit=False)
            member.user = request.user
            member.save()
            return redirect('profile')
    else:
        form = HouseholdMemberForm()
    return render(request, 'add_household_member.html', {'form': form})

@login_required
def edit_household_member(request, member_id):
    member = get_object_or_404(HouseholdMember, id=member_id, user=request.user)
    if request.method == 'POST':
        form = HouseholdMemberForm(request.POST, instance=member) 
        if form.is_valid():
            form.save()
            return redirect('profile')
    else:
        form = HouseholdMemberForm(instance=member)
    return render(request, 'edit_household_member.html', {'form': form, 'member': member})

@login_required
def delete_household_member(request, member_id):
    member = get_object_or_404(HouseholdMember, id=member_id, user=request.user)
    member.delete()
    return redirect('profile')

@login_required
def generate_meal_plan(request, member_id):
    """Generate meal plan for a household member"""
    household_member = get_object_or_404(HouseholdMember, id=member_id, user=request.user)
    
    # Show loading page for first visit (no generated parameter)
    if 'generated' not in request.GET:
        return render(request, 'meal_plan_loading.html', {
            'member_id': member_id,
            'household_member': household_member
        })
    
    try:
        print(f"DEBUG: Starting meal plan generation for {household_member.name}")
        
        # Calculate per-person budget
        weekly_budget = MealPlanService.calculate_per_person_budget(request.user, household_member)
        print(f"DEBUG: Weekly budget calculated: {weekly_budget}")
        
        # Generate meal plan
        result = MealPlanService.generate_meal_plan(household_member, weekly_budget)
        print(f"DEBUG: Meal plan result: {result}")
        
        if result['success']:
            print(f"DEBUG: Meal plan generated successfully")
            print(f"DEBUG: Meal plan keys: {result['meal_plan'].keys() if 'meal_plan' in result else 'No meal_plan key'}")
            
            return render(request, 'meal_plan.html', {
                'meal_plan': result['meal_plan'],
                'member_info': result['member_info'],
                'nutrition_summary': result.get('nutrition_summary', {}),
                'shopping_list': result.get('shopping_list', []),
                'household_member': household_member,
                'source': result.get('source', 'local_generator')
            })
        else:
            error_msg = f"Failed to generate meal plan: {result.get('error', 'Unknown error')}"
            print(f"DEBUG: {error_msg}")
            messages.error(request, error_msg)
            return redirect('profile')
            
    except Exception as e:
        error_msg = f"Error generating meal plan: {str(e)}"
        print(f"DEBUG: Exception: {error_msg}")
        import traceback
        traceback.print_exc()
        messages.error(request, error_msg)
        return redirect('profile')

@login_required
def download_meal_plan(request, member_id):
    """Download meal plan as PDF or JSON"""
    household_member = get_object_or_404(HouseholdMember, id=member_id, user=request.user)
    
    # Calculate per-person budget
    weekly_budget = MealPlanService.calculate_per_person_budget(request.user, household_member)
    
    # Generate meal plan
    result = MealPlanService.generate_meal_plan(household_member, weekly_budget)
    
    if not result['success']:
        messages.error(request, "Failed to generate meal plan for download")
        return redirect('profile')
    
    # For now, return JSON (you can implement PDF generation later)
    import json
    from django.http import HttpResponse
    
    response_data = {
        'meal_plan': result['meal_plan'],
        'member_info': result['member_info'],
        'generated_at': timezone.now().isoformat()
    }
    
    response = HttpResponse(
        json.dumps(response_data, indent=2),
        content_type='application/json'
    )
    response['Content-Disposition'] = f'attachment; filename="meal_plan_{household_member.name}.json"'
    return response

@login_required
def api_generate_meal_plan(request, member_id):
    """API endpoint for generating meal plan (for AJAX calls)"""
    if request.method == 'POST':
        household_member = get_object_or_404(HouseholdMember, id=member_id, user=request.user)
        
        # Calculate per-person budget
        weekly_budget = MealPlanService.calculate_per_person_budget(request.user, household_member)
        
        # Generate meal plan
        result = MealPlanService.generate_meal_plan(household_member, weekly_budget)
        
        return JsonResponse(result)
    
    return JsonResponse({'success': False, 'error': 'Invalid method'})


@login_required
def shopping_list(request):
    """Shopping list page (under development)"""
    return render(request, 'shopping_list.html')
