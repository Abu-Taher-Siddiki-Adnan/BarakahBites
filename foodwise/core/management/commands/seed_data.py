from django.core.management.base import BaseCommand
from core.models import FoodItem, Resource

class Command(BaseCommand):
    help = 'Seeds the database with initial food items and resources'

    def handle(self, *args, **options):
        # Food Items Data
        food_items = [
            # Fruits
            {'name': 'Apple', 'category': 'fruit', 'typical_expiration_days': 14, 'cost_per_unit': 0.5},
            {'name': 'Banana', 'category': 'fruit', 'typical_expiration_days': 7, 'cost_per_unit': 0.3},
            {'name': 'Orange', 'category': 'fruit', 'typical_expiration_days': 21, 'cost_per_unit': 0.4},
            {'name': 'Grapes', 'category': 'fruit', 'typical_expiration_days': 5, 'cost_per_unit': 2.0},
            
            # Vegetables
            {'name': 'Carrot', 'category': 'vegetable', 'typical_expiration_days': 21, 'cost_per_unit': 0.2},
            {'name': 'Broccoli', 'category': 'vegetable', 'typical_expiration_days': 7, 'cost_per_unit': 1.5},
            {'name': 'Spinach', 'category': 'vegetable', 'typical_expiration_days': 5, 'cost_per_unit': 1.0},
            {'name': 'Potato', 'category': 'vegetable', 'typical_expiration_days': 30, 'cost_per_unit': 0.3},
            
            # Dairy
            {'name': 'Milk', 'category': 'dairy', 'typical_expiration_days': 7, 'cost_per_unit': 1.2},
            {'name': 'Cheese', 'category': 'dairy', 'typical_expiration_days': 14, 'cost_per_unit': 3.0},
            {'name': 'Yogurt', 'category': 'dairy', 'typical_expiration_days': 10, 'cost_per_unit': 0.8},
            {'name': 'Eggs', 'category': 'dairy', 'typical_expiration_days': 28, 'cost_per_unit': 2.5},
            
            # Meat
            {'name': 'Chicken Breast', 'category': 'meat', 'typical_expiration_days': 3, 'cost_per_unit': 5.0},
            {'name': 'Beef', 'category': 'meat', 'typical_expiration_days': 3, 'cost_per_unit': 8.0},
            {'name': 'Fish', 'category': 'meat', 'typical_expiration_days': 2, 'cost_per_unit': 6.0},
            
            # Grains
            {'name': 'Rice', 'category': 'grain', 'typical_expiration_days': 365, 'cost_per_unit': 1.0},
            {'name': 'Pasta', 'category': 'grain', 'typical_expiration_days': 365, 'cost_per_unit': 1.5},
            {'name': 'Bread', 'category': 'grain', 'typical_expiration_days': 7, 'cost_per_unit': 2.0},
            {'name': 'Oats', 'category': 'grain', 'typical_expiration_days': 180, 'cost_per_unit': 2.5},
            
            # Beverages
            {'name': 'Orange Juice', 'category': 'beverage', 'typical_expiration_days': 14, 'cost_per_unit': 3.0},
        ]

        # Resources Data
        resources = [
            # Waste Reduction
            {'title': '10 Ways to Reduce Food Waste at Home', 'description': 'Practical tips to minimize food waste in your household', 'category': 'waste_reduction', 'resource_type': 'article', 'url': 'https://example.com/reduce-waste'},
            {'title': 'Proper Food Storage Guide', 'description': 'Learn how to store different foods to maximize freshness', 'category': 'waste_reduction', 'resource_type': 'article', 'url': 'https://example.com/food-storage'},
            {'title': 'Understanding Expiry Dates', 'description': 'Learn the difference between best before and use by dates', 'category': 'waste_reduction', 'resource_type': 'video', 'url': 'https://example.com/expiry-dates'},
            
            # Budget Tips
            {'title': 'Meal Planning on a Budget', 'description': 'How to plan nutritious meals without overspending', 'category': 'budget_tips', 'resource_type': 'article', 'url': 'https://example.com/budget-meals'},
            {'title': 'Smart Grocery Shopping Tips', 'description': 'Save money while buying quality ingredients', 'category': 'budget_tips', 'resource_type': 'article', 'url': 'https://example.com/smart-shopping'},
            {'title': 'Bulk Cooking for Savings', 'description': 'Prepare meals in bulk to save time and money', 'category': 'budget_tips', 'resource_type': 'video', 'url': 'https://example.com/bulk-cooking'},
            
            # Storage Tips
            {'title': 'Freezing Food Properly', 'description': 'Best practices for freezing different types of food', 'category': 'storage_tips', 'resource_type': 'article', 'url': 'https://example.com/freezing-tips'},
            {'title': 'Organizing Your Refrigerator', 'description': 'Maximize fridge space and keep food fresh longer', 'category': 'storage_tips', 'resource_type': 'article', 'url': 'https://example.com/fridge-organization'},
            {'title': 'Pantry Organization Guide', 'description': 'Keep your dry goods fresh and accessible', 'category': 'storage_tips', 'resource_type': 'video', 'url': 'https://example.com/pantry-organization'},
            
            # Nutrition
            {'title': 'Balanced Diet Principles', 'description': 'Understanding nutritional needs for different age groups', 'category': 'nutrition', 'resource_type': 'article', 'url': 'https://example.com/balanced-diet'},
            {'title': 'Halal Nutrition Guide', 'description': 'Nutritional advice following Islamic dietary laws', 'category': 'nutrition', 'resource_type': 'article', 'url': 'https://example.com/halal-nutrition'},
            {'title': 'Seasonal Eating Benefits', 'description': 'Why eating seasonal produce is better for you and the environment', 'category': 'nutrition', 'resource_type': 'video', 'url': 'https://example.com/seasonal-eating'},
            
            # Meal Planning
            {'title': 'Weekly Meal Planning Template', 'description': 'Free template to plan your meals for the week', 'category': 'meal_planning', 'resource_type': 'article', 'url': 'https://example.com/meal-template'},
            {'title': 'Quick Healthy Recipes', 'description': '30-minute meals for busy families', 'category': 'meal_planning', 'resource_type': 'article', 'url': 'https://example.com/quick-recipes'},
            {'title': 'Ramadan Meal Planning', 'description': 'Special meal plans for fasting during Ramadan', 'category': 'meal_planning', 'resource_type': 'video', 'url': 'https://example.com/ramadan-meals'},
            {'title': 'Leftover Transformation Ideas', 'description': 'Creative ways to repurpose leftovers into new meals', 'category': 'meal_planning', 'resource_type': 'article', 'url': 'https://example.com/leftover-ideas'},
        ]

        # Create Food Items
        for item_data in food_items:
            FoodItem.objects.get_or_create(**item_data)
            self.stdout.write(f"Created/Found: {item_data['name']}")

        # Create Resources
        for resource_data in resources:
            Resource.objects.get_or_create(**resource_data)
            self.stdout.write(f"Created/Found: {resource_data['title']}")

        self.stdout.write(
            self.style.SUCCESS('Successfully seeded database with 20 food items and 16 resources!')
        )