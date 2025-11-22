from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from datetime import timedelta

class CustomUser(AbstractUser):
    # Add custom fields
    HOUSEHOLD_SIZES = [
        (1, '1 person'),
        (2, '2 people'),
        (3, '3-4 people'),
        (4, '5-6 people'),
        (5, '7+ people'),
    ]
    
    DIETARY_PREFERENCES = [
        ('none', 'No specific diet'),
        ('vegetarian', 'Vegetarian'),
        ('vegan', 'Vegan'),
        ('halal', 'Halal'),
        ('gluten_free', 'Gluten Free'),
    ]
    
    household_size = models.PositiveSmallIntegerField(choices=HOUSEHOLD_SIZES, default=1)
    dietary_preferences = models.CharField(max_length=20, choices=DIETARY_PREFERENCES, default='none')
    division = models.CharField(max_length=50, blank=True, null=True)
    district = models.CharField(max_length=50, blank=True, null=True)
    budget_range = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Weekly budget in local currency")

    receive_expiry_alerts = models.BooleanField(default=True)
    alert_days_before = models.PositiveIntegerField(default=3, help_text="Days before expiry to send alerts")

    def __str__(self):
        return f"{self.username} - {self.get_household_size_display()}"

class FoodItem(models.Model):
    CATEGORIES = [
        ('fruit', 'Fruit'),
        ('vegetable', 'Vegetable'),
        ('dairy', 'Dairy'),
        ('meat', 'Meat'),
        ('grain', 'Grain'),
        ('beverage', 'Beverage'),
        ('snack', 'Snack'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORIES)
    typical_expiration_days = models.PositiveIntegerField(help_text="Typical shelf life in days")
    cost_per_unit = models.DecimalField(max_digits=6, decimal_places=2, help_text="Cost in local currency")
    
    def __str__(self):
        return f"{self.name} ({self.category})"

class UserFoodLog(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    quantity = models.FloatField(default=0.0)
    date_consumed = models.DateField(auto_now_add=True)
    notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.food_item.name}"
    
class Inventory(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    food_item = models.ForeignKey(FoodItem, on_delete=models.CASCADE)
    quantity = models.FloatField(default=0.0)
    added_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField(blank=True, null=True)

    was_wasted = models.BooleanField(default=False)
    wasted_date = models.DateField(blank=True, null=True)
    waste_reason = models.CharField(max_length=100, blank=True, null=True)    
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'food_item', 'expiry_date'], 
                name='unique_item_per_user_expiry'
            )
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.food_item.name} - {self.expiry_date}"
    
    def clean(self):
        """Validate that quantity is positive"""
        if self.quantity <= 0:
            raise ValidationError('Quantity must be greater than zero')
    
    @property
    def days_until_expiry(self):
        if self.expiry_date:
            return (self.expiry_date - timezone.now().date()).days
        return None
    
    @property
    def expiry_status(self):
        if not self.expiry_date:
            return 'unknown'
        days = self.days_until_expiry
        if days < 0:
            return 'expired'
        elif days <= 3:
            return 'critical'
        elif days <= 7:
            return 'warning'
        else:
            return 'good'

    def save(self, *args, **kwargs):
        # Auto-set expiry date if not provided
        if not self.expiry_date and self.food_item.typical_expiration_days:
            self.expiry_date = timezone.now().date() + timedelta(days=self.food_item.typical_expiration_days)
        
        self.full_clean()  # Run validation
        super().save(*args, **kwargs)


class Resource(models.Model):
    CATEGORIES = [
        ('waste_reduction', 'Waste Reduction'),
        ('budget_tips', 'Budget Tips'),
        ('storage_tips', 'Storage Tips'),
        ('nutrition', 'Nutrition'),
        ('meal_planning', 'Meal Planning'),
    ]
    
    TYPES = [
        ('article', 'Article'),
        ('video', 'Video'),
        ('tip', 'Quick Tip'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    url = models.URLField(blank=True, null=True)
    category = models.CharField(max_length=20, choices=CATEGORIES)
    resource_type = models.CharField(max_length=10, choices=TYPES)
    
    def __str__(self):
        return self.title

class ImageUpload(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='uploads/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    description = models.CharField(max_length=200, blank=True)
    
    # Processing fields
    processed_text = models.TextField(blank=True, null=True, help_text="OCR extracted text")
    processing_status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('processing', 'Processing'),
            ('completed', 'Completed'),
            ('failed', 'Failed')
        ],
        default='pending'
    )
    processed_at = models.DateTimeField(blank=True, null=True)
    
    # Add association fields
    associated_inventory = models.ForeignKey(Inventory, on_delete=models.SET_NULL, null=True, blank=True)
    associated_food_log = models.ForeignKey(UserFoodLog, on_delete=models.SET_NULL, null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.uploaded_at}"

class ProcessedFoodItem(models.Model):
    """Temporary storage for processed food items before adding to inventory"""
    image_upload = models.ForeignKey(ImageUpload, on_delete=models.CASCADE, related_name='processed_items')
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=FoodItem.CATEGORIES)
    quantity = models.DecimalField(max_digits=6, decimal_places=2, default=1.0)
    shelf_life_days = models.PositiveIntegerField(help_text="Estimated shelf life in days")
    confidence = models.FloatField(default=0.0, help_text="AI confidence score")
    
    def __str__(self):
        return f"{self.name} ({self.category})"
    
    
class ExpiryAlert(models.Model):
    ALERT_TYPES = [
        ('expiry', 'Expiry Alert'),
        ('waste', 'Waste Prediction'),
        ('recipe', 'Recipe Suggestion'),
    ]
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    inventory_item = models.ForeignKey(Inventory, on_delete=models.CASCADE)
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    recipe_suggestions = models.JSONField(blank=True, null=True, help_text="AI-generated recipe suggestions")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.alert_type} - {self.inventory_item.food_item.name}"

class WastePrevention(models.Model):
    """Track how many items were saved from being wasted"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    items_used = models.PositiveIntegerField(default=0)
    prevention_date = models.DateField(auto_now_add=True)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.items_used} items - {self.prevention_date}"
    
class WastePrediction(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    predicted_waste_items = models.JSONField(help_text="List of items predicted to be wasted")
    prediction_confidence = models.FloatField(default=0.0)
    predicted_date = models.DateField()
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - Waste Prediction {self.predicted_date}"




class HouseholdMember(models.Model):
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
    ]
    
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='household_members')
    name = models.CharField(max_length=100)
    age = models.PositiveIntegerField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    height = models.FloatField(help_text="Height in cm")  # Using cm for simplicity
    weight = models.FloatField(help_text="Weight in kg")
    ACTIVITY_LEVEL_CHOICES = [
        ('sedentary', 'Sedentary'),
        ('light', 'Lightly active'),
        ('moderate', 'Moderately active'),
        ('active', 'Active'),
        ('very_active', 'Very active'),
    ]
    activity_level = models.CharField(max_length=20, choices=ACTIVITY_LEVEL_CHOICES, default='moderate')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def bmi(self):
        """Calculate BMI: weight(kg) / (height(m) ^ 2)"""
        if self.height > 0:
            height_in_m = self.height / 100  # Convert cm to meters
            return round(self.weight / (height_in_m ** 2), 1)
        return 0

    @property
    def bmi_category(self):
        """Get BMI category"""
        bmi = self.bmi
        if bmi < 18.5:
            return "Underweight"
        elif 18.5 <= bmi < 25:
            return "Normal weight"
        elif 25 <= bmi < 30:
            return "Overweight"
        else:
            return "Obese"

    @property
    def daily_calorie_needs(self):
        """Simple weight-based calorie calculation"""
        # Basic maintenance: weight(kg) × 30
        maintenance_calories = self.weight * 30
        return int(maintenance_calories)

    def _str_(self):
        return f"{self.name} ({self.user.username})"

