from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, FoodItem, UserFoodLog, Inventory, Resource, ImageUpload

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'household_size', 'dietary_preferences', 'division', 'district']  # REMOVED 'location'
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('household_size', 'dietary_preferences', 'division', 'district', 'budget_range')
        }),
    )

@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'typical_expiration_days', 'cost_per_unit']
    list_filter = ['category']
    search_fields = ['name']

@admin.register(UserFoodLog)
class UserFoodLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'food_item', 'quantity', 'date_consumed']
    list_filter = ['date_consumed', 'user']

@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ['user', 'food_item', 'quantity', 'added_date', 'expiry_date']
    list_filter = ['user', 'added_date']

@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'resource_type']
    list_filter = ['category', 'resource_type']

@admin.register(ImageUpload)
class ImageUploadAdmin(admin.ModelAdmin):
    list_display = ['user', 'uploaded_at', 'description']