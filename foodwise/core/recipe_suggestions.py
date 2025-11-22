import json
import requests
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import Inventory, FoodItem

class SpoonacularRecipeService:
    """Use Spoonacular API for professional recipe suggestions"""
    
    @staticmethod
    def generate_recipes_for_item(user, inventory_item, max_recipes=3):
        """
        Generate recipes using Spoonacular API
        """
        try:
            api_key = '0f77c70f3329483aa759a0b5dcd7734d'  # Your API key
            
            # Get user's available inventory
            available_items = Inventory.objects.filter(
                user=user,
                was_wasted=False,
                expiry_date__gte=timezone.now().date()
            ).select_related('food_item')[:8]  # Get more items for better matching
            
            # Build ingredients list - include main ingredient and other available items
            ingredients_list = [inventory_item.food_item.name.lower()]
            
            # Add other available ingredients (limit to avoid too many ingredients)
            for item in available_items:
                if item.food_item.name.lower() != inventory_item.food_item.name.lower():
                    ingredients_list.append(item.food_item.name.lower())
            
            # Remove duplicates and limit to reasonable number
            ingredients_list = list(set(ingredients_list))[:10]
            
            print(f"Searching recipes with ingredients: {ingredients_list}")
            
            # Call Spoonacular API to find recipes by ingredients
            recipes_data = SpoonacularRecipeService.find_recipes_by_ingredients(
                ingredients_list, api_key, max_recipes
            )
            
            if recipes_data:
                # Get detailed recipe information for the best matches
                detailed_recipes = SpoonacularRecipeService.get_recipe_details(
                    [recipe['id'] for recipe in recipes_data], api_key
                )
                return detailed_recipes
            else:
                return SpoonacularRecipeService.get_fallback_recipes(inventory_item.food_item.name)
                
        except Exception as e:
            print(f"Spoonacular API failed: {e}")
            return SpoonacularRecipeService.get_fallback_recipes(inventory_item.food_item.name)
    
    @staticmethod
    def find_recipes_by_ingredients(ingredients, api_key, max_recipes=3):
        """
        Find recipes that use the specified ingredients
        """
        try:
            url = "https://api.spoonacular.com/recipes/findByIngredients"
            params = {
                'ingredients': ','.join(ingredients),
                'number': max_recipes,
                'apiKey': api_key,
                'ranking': 2,  # Maximize used ingredients
                'ignorePantry': True,  # Ignore common pantry items
                'limitLicense': False
            }
            
            print(f"Calling Spoonacular API: {url}")
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                recipes = response.json()
                print(f"Found {len(recipes)} recipes from Spoonacular")
                return recipes
            else:
                print(f"Spoonacular API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"Spoonacular API call failed: {e}")
            return None
    
    @staticmethod
    def get_recipe_details(recipe_ids, api_key):
        """
        Get detailed recipe information
        """
        try:
            detailed_recipes = []
            
            for recipe_id in recipe_ids:
                # Get recipe information
                info_url = f"https://api.spoonacular.com/recipes/{recipe_id}/information"
                info_params = {
                    'apiKey': api_key,
                    'includeNutrition': False
                }
                
                info_response = requests.get(info_url, params=info_params, timeout=10)
                
                if info_response.status_code == 200:
                    recipe_info = info_response.json()
                    
                    # Get analyzed instructions
                    instructions_url = f"https://api.spoonacular.com/recipes/{recipe_id}/analyzedInstructions"
                    instructions_params = {'apiKey': api_key}
                    
                    instructions_response = requests.get(instructions_url, params=instructions_params, timeout=10)
                    instructions = []
                    
                    if instructions_response.status_code == 200:
                        instructions_data = instructions_response.json()
                        if instructions_data:
                            for section in instructions_data:
                                for step in section.get('steps', []):
                                    instructions.append(step['step'])
                    
                    # Format the recipe
                    formatted_recipe = {
                        "name": recipe_info.get('title', 'Unknown Recipe'),
                        "description": SpoonacularRecipeService.generate_description(recipe_info),
                        "cuisine": ', '.join(recipe_info.get('cuisines', ['Various'])),
                        "prep_time": f"{recipe_info.get('readyInMinutes', 30)} minutes",
                        "difficulty": SpoonacularRecipeService.get_difficulty(recipe_info.get('readyInMinutes', 30)),
                        "ingredients": [
                            {
                                "name": ing.get('name', 'Unknown').title(),
                                "quantity": f"{ing.get('amount', 1):.1f} {ing.get('unit', 'unit')}",
                                "note": ing.get('original', '')
                            }
                            for ing in recipe_info.get('extendedIngredients', [])[:12]  # Limit ingredients
                        ],
                        "instructions": instructions if instructions else [
                            "Check the original recipe for detailed instructions",
                            "Adjust based on your available ingredients",
                            "Enjoy your meal!"
                        ],
                        "source": "spoonacular",
                        "image": recipe_info.get('image'),
                        "servings": recipe_info.get('servings', 2),
                        "sourceUrl": recipe_info.get('sourceUrl', '')
                    }
                    
                    detailed_recipes.append(formatted_recipe)
            
            return detailed_recipes
            
        except Exception as e:
            print(f"Getting recipe details failed: {e}")
            return None
    
    @staticmethod
    def generate_description(recipe_info):
        """Generate a descriptive text for the recipe"""
        title = recipe_info.get('title', '')
        cuisines = recipe_info.get('cuisines', [])
        diets = recipe_info.get('diets', [])
        
        description_parts = []
        
        if cuisines:
            description_parts.append(f"{cuisines[0]} cuisine")
        
        if diets:
            description_parts.append(f"{diets[0]}-friendly")
        
        if recipe_info.get('veryHealthy', False):
            description_parts.append("healthy")
        
        if recipe_info.get('veryPopular', False):
            description_parts.append("popular")
        
        if description_parts:
            return f"A {', '.join(description_parts)} recipe: {title}"
        else:
            return f"A delicious recipe: {title}"
    
    @staticmethod
    def get_difficulty(prep_time):
        """Determine difficulty based on preparation time"""
        if prep_time <= 20:
            return "Easy"
        elif prep_time <= 45:
            return "Medium"
        else:
            return "Advanced"
    
    @staticmethod
    def get_fallback_recipes(main_ingredient):
        """Fallback recipes when API fails"""
        return [
            {
                "name": f"Quick {main_ingredient.title()} Stir-Fry",
                "description": f"Simple and delicious way to use {main_ingredient}",
                "cuisine": "Asian Fusion",
                "prep_time": "15 minutes",
                "difficulty": "Easy",
                "ingredients": [
                    {"name": main_ingredient.title(), "quantity": "2 cups", "note": "Main ingredient"},
                    {"name": "Vegetable Oil", "quantity": "2 tbsp", "note": "For cooking"},
                    {"name": "Garlic", "quantity": "3 cloves", "note": "Minced"},
                    {"name": "Soy Sauce", "quantity": "2 tbsp", "note": "For seasoning"},
                    {"name": "Optional Vegetables", "quantity": "1 cup", "note": "Bell peppers, onions, etc."}
                ],
                "instructions": [
                    f"Prepare {main_ingredient} by washing and cutting into pieces",
                    "Heat oil in a pan or wok over medium-high heat",
                    "Add garlic and sauté until fragrant (30 seconds)",
                    f"Add {main_ingredient} and stir-fry for 5-7 minutes until tender",
                    "Add soy sauce and any other vegetables",
                    "Cook for 2 more minutes and serve hot"
                ],
                "source": "fallback",
                "image": None
            }
        ]


class RecipeSuggestionService:
    """Main recipe suggestion service using Spoonacular"""
    
    @staticmethod
    def generate_recipes_for_item(user, inventory_item, max_recipes=3):
        """
        Main method to generate recipes using Spoonacular API
        """
        try:
            # Use Spoonacular API directly
            recipes = SpoonacularRecipeService.generate_recipes_for_item(
                user, inventory_item, max_recipes
            )
            
            if recipes:
                print(f"Successfully generated {len(recipes)} recipes from Spoonacular")
                return recipes
            else:
                print("Spoonacular returned no recipes, using fallback")
                return SpoonacularRecipeService.get_fallback_recipes(inventory_item.food_item.name)
                
        except Exception as e:
            print(f"Recipe generation completely failed: {e}")
            return SpoonacularRecipeService.get_fallback_recipes(inventory_item.food_item.name)