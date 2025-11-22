from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', views.custom_logout, name='logout'),
    
    # Password change URLs
    path('password-change/', 
         auth_views.PasswordChangeView.as_view(template_name='password_change.html'), 
         name='password_change'),
    path('password-change/done/', 
         auth_views.PasswordChangeDoneView.as_view(template_name='password_change_done.html'), 
         name='password_change_done'),
    
    # App URLs
    path('food-log/', views.food_log, name='food_log'),
    path('inventory/', views.inventory_list, name='inventory_list'),
    path('inventory/delete/<int:item_id>/', views.delete_inventory_item, name='delete_inventory_item'),
    path('resources/', views.resources_list, name='resources_list'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),

    path('profile/add-member/', views.add_household_member, name='add_household_member'),
    path('profile/edit-member/<int:member_id>/', views.edit_household_member, name='edit_household_member'),
    path('profile/delete-member/<int:member_id>/', views.delete_household_member, name='delete_household_member'),
    
    # Food Scanner URLs - ADD THESE
    path('food-scanner/', views.image_upload, name='image_upload'),
    path('food-scanner/results/<int:upload_id>/', views.image_upload_results, name='image_upload_results'),
    path('food-scanner/process/<int:upload_id>/', views.process_image_upload, name='process_image_upload'),
    path('food-scanner/status/<int:upload_id>/', views.get_processing_status, name='get_processing_status'),

    # Alert URLs
    path('alerts/', views.alerts_dashboard, name='alerts_dashboard'),
    path('alerts/recipes/<int:inventory_id>/', views.get_recipe_suggestions, name='get_recipe_suggestions'),
    path('alerts/preferences/', views.update_alert_preferences, name='update_alert_preferences'),
    path('alerts/comprehensive-recipe/', views.comprehensive_recipe, name='comprehensive_recipe'),
    path('alerts/use-recipe/', views.use_recipe, name='use_recipe'),

     # Meal plan URLs
    path('meal-plan/<int:member_id>/', views.generate_meal_plan, name='generate_meal_plan'),
    path('meal-plan/<int:member_id>/download/', views.download_meal_plan, name='download_meal_plan'),
    
    path('shopping-list/', views.shopping_list, name='shopping_list'),
]