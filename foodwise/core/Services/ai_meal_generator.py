# Services/ai_meal_generator.py
import random
import json
from datetime import datetime

class AIMealGenerator:
    """AI-powered meal plan generator with personalization"""
    
    # Extensive food database with categories and nutritional info
    FOOD_DATABASE = {
        'proteins': {
            'chicken_breast': {'calories': 165, 'protein': 31, 'carbs': 0, 'fat': 3.6, 'cost': 2.5},
            'salmon': {'calories': 206, 'protein': 22, 'carbs': 0, 'fat': 13, 'cost': 4.0},
            'tofu': {'calories': 76, 'protein': 8, 'carbs': 2, 'fat': 4, 'cost': 1.5},
            'lentils': {'calories': 116, 'protein': 9, 'carbs': 20, 'fat': 0.4, 'cost': 0.8},
            'eggs': {'calories': 155, 'protein': 13, 'carbs': 1, 'fat': 11, 'cost': 0.3},
            'greek_yogurt': {'calories': 59, 'protein': 10, 'carbs': 4, 'fat': 0.4, 'cost': 1.0},
            'chickpeas': {'calories': 139, 'protein': 7, 'carbs': 22, 'fat': 2.4, 'cost': 0.7}
        },
        'carbs': {
            'quinoa': {'calories': 120, 'protein': 4, 'carbs': 21, 'fat': 2, 'cost': 1.2},
            'brown_rice': {'calories': 112, 'protein': 2.6, 'carbs': 23, 'fat': 0.9, 'cost': 0.5},
            'sweet_potato': {'calories': 86, 'protein': 1.6, 'carbs': 20, 'fat': 0.1, 'cost': 0.4},
            'oats': {'calories': 150, 'protein': 5, 'carbs': 27, 'fat': 2.5, 'cost': 0.3},
            'whole_wheat_bread': {'calories': 79, 'protein': 3, 'carbs': 13, 'fat': 1, 'cost': 0.2}
        },
        'vegetables': {
            'broccoli': {'calories': 34, 'protein': 2.8, 'carbs': 7, 'fat': 0.4, 'cost': 0.6},
            'spinach': {'calories': 23, 'protein': 2.9, 'carbs': 3.6, 'fat': 0.4, 'cost': 0.8},
            'bell_peppers': {'calories': 31, 'protein': 1, 'carbs': 6, 'fat': 0.3, 'cost': 0.7},
            'carrots': {'calories': 41, 'protein': 0.9, 'carbs': 10, 'fat': 0.2, 'cost': 0.3},
            'tomatoes': {'calories': 18, 'protein': 0.9, 'carbs': 3.9, 'fat': 0.2, 'cost': 0.5}
        },
        'fruits': {
            'berries': {'calories': 57, 'protein': 0.7, 'carbs': 14, 'fat': 0.3, 'cost': 1.5},
            'apple': {'calories': 52, 'protein': 0.3, 'carbs': 14, 'fat': 0.2, 'cost': 0.4},
            'banana': {'calories': 89, 'protein': 1.1, 'carbs': 23, 'fat': 0.3, 'cost': 0.3}
        },
        'fats': {
            'avocado': {'calories': 160, 'protein': 2, 'carbs': 9, 'fat': 15, 'cost': 1.2},
            'almonds': {'calories': 164, 'protein': 6, 'carbs': 6, 'fat': 14, 'cost': 1.0},
            'olive_oil': {'calories': 119, 'protein': 0, 'carbs': 0, 'fat': 14, 'cost': 0.4}
        }
    }
    
    MEAL_TEMPLATES = {
        'breakfast': [
            {
                'name': 'Protein Power Breakfast',
                'base_template': ['proteins', 'carbs', 'fruits'],
                'description_templates': [
                    "Energizing {protein} with {carb} and fresh {fruit}",
                    "Protein-packed {protein} combined with {carb} and {fruit}"
                ]
            },
            {
                'name': 'Healthy Start Bowl',
                'base_template': ['carbs', 'fruits', 'fats'],
                'description_templates': [
                    "Nutritious {carb} bowl with {fruit} and {fat}",
                    "Wholesome {carb} mixed with {fruit} and crunchy {fat}"
                ]
            }
        ],
        'lunch': [
            {
                'name': 'Balanced Power Lunch',
                'base_template': ['proteins', 'carbs', 'vegetables'],
                'description_templates': [
                    "Lean {protein} with {carb} and roasted {vegetable}",
                    "Grilled {protein} served with {carb} and fresh {vegetable}"
                ]
            },
            {
                'name': 'Plant-Based Delight',
                'base_template': ['proteins', 'vegetables', 'fats'],
                'description_templates': [
                    "Plant-powered {protein} with {vegetable} and {fat}",
                    "Vegetarian {protein} combined with {vegetable} and {fat}"
                ]
            }
        ],
        'dinner': [
            {
                'name': 'Hearty Evening Meal',
                'base_template': ['proteins', 'carbs', 'vegetables'],
                'description_templates': [
                    "Satisfying {protein} with {carb} and steamed {vegetable}",
                    "Comforting {protein} paired with {carb} and {vegetable}"
                ]
            }
        ]
    }
    
    @staticmethod
    def generate_personalized_meal_plan(household_member, weekly_budget):
        """Generate truly personalized meal plans based on member profile"""
        
        # Analyze member profile for personalization
        profile_analysis = AIMealGenerator.analyze_member_profile(household_member)
        
        # Generate unique meals based on profile
        meal_plan = {
            'breakfast': AIMealGenerator.generate_meal('breakfast', profile_analysis),
            'lunch': AIMealGenerator.generate_meal('lunch', profile_analysis),
            'dinner': AIMealGenerator.generate_meal('dinner', profile_analysis),
            'snacks': AIMealGenerator.generate_snacks(profile_analysis)
        }
        
        return meal_plan
    
    @staticmethod
    def analyze_member_profile(member):
        """Analyze member profile to determine meal preferences"""
        
        analysis = {
            'age': member.age,
            'bmi': getattr(member, 'bmi', 22),
            'activity_level': getattr(member, 'activity_level', 'moderate'),
            'dietary_restrictions': getattr(member, 'dietary_restrictions', 'none'),
            'calorie_needs': getattr(member, 'daily_calorie_needs', 2000),
            'protein_preference': 'medium',
            'carb_preference': 'balanced',
            'budget_tier': 'medium'
        }
        
        # Determine protein preference based on activity level and age
        if analysis['activity_level'] in ['active', 'very_active']:
            analysis['protein_preference'] = 'high'
        elif analysis['age'] > 65:
            analysis['protein_preference'] = 'high'  # Seniors need more protein
        elif analysis['age'] < 18:
            analysis['protein_preference'] = 'medium'
        
        # Determine carb preference
        if analysis['activity_level'] in ['sedentary', 'light']:
            analysis['carb_preference'] = 'low'
        else:
            analysis['carb_preference'] = 'balanced'
        
        # Budget analysis
        budget = getattr(member, 'calculated_budget', 50)
        if budget < 30:
            analysis['budget_tier'] = 'low'
        elif budget > 80:
            analysis['budget_tier'] = 'high'
        else:
            analysis['budget_tier'] = 'medium'
        
        return analysis
    
    @staticmethod
    def generate_meal(meal_type, profile_analysis):
        """Generate a unique meal based on profile analysis"""
        
        # Select appropriate template
        templates = AIMealGenerator.MEAL_TEMPLATES.get(meal_type, [])
        template = random.choice(templates) if templates else AIMealGenerator.MEAL_TEMPLATES['lunch'][0]
        
        # Generate unique ingredients based on profile
        ingredients = AIMealGenerator.select_ingredients(template['base_template'], profile_analysis)
        
        # Calculate nutrition based on ingredients
        nutrition = AIMealGenerator.calculate_nutrition(ingredients)
        
        # Adjust portion sizes based on calorie needs
        nutrition = AIMealGenerator.adjust_portions(nutrition, profile_analysis['calorie_needs'], meal_type)
        
        # Generate creative description
        description = AIMealGenerator.generate_description(template, ingredients)
        
        # Generate creative name
        meal_name = AIMealGenerator.generate_meal_name(meal_type, ingredients, profile_analysis)
        
        return {
            'name': meal_name,
            'description': description,
            'calories': nutrition['calories'],
            'protein': nutrition['protein'],
            'carbs': nutrition['carbs'],
            'fat': nutrition['fat'],
            'ingredients': AIMealGenerator.format_ingredients(ingredients),
            'prep_time': AIMealGenerator.generate_prep_time(ingredients),
            'cost': nutrition['cost'],
            'unique_id': f"{meal_type}_{datetime.now().strftime('%H%M%S')}_{random.randint(1000,9999)}"
        }
    
    @staticmethod
    def select_ingredients(categories, profile_analysis):
        """Intelligently select ingredients based on profile"""
        
        ingredients = {}
        
        for category in categories:
            available_items = list(AIMealGenerator.FOOD_DATABASE[category].keys())
            
            # Filter based on dietary restrictions
            if profile_analysis['dietary_restrictions'] == 'vegetarian':
                available_items = [item for item in available_items if item not in ['chicken_breast', 'salmon']]
            elif profile_analysis['dietary_restrictions'] == 'vegan':
                available_items = [item for item in available_items if item not in ['chicken_breast', 'salmon', 'eggs', 'greek_yogurt']]
            
            # Filter based on budget
            if profile_analysis['budget_tier'] == 'low':
                available_items = [item for item in available_items 
                                 if AIMealGenerator.FOOD_DATABASE[category][item]['cost'] < 1.0]
            elif profile_analysis['budget_tier'] == 'high':
                available_items = [item for item in available_items 
                                 if AIMealGenerator.FOOD_DATABASE[category][item]['cost'] > 0.5]
            
            # Select based on protein preference
            if category == 'proteins':
                if profile_analysis['protein_preference'] == 'high':
                    # Prefer high-protein options
                    available_items.sort(key=lambda x: AIMealGenerator.FOOD_DATABASE[category][x]['protein'], reverse=True)
                elif profile_analysis['protein_preference'] == 'low':
                    available_items.sort(key=lambda x: AIMealGenerator.FOOD_DATABASE[category][x]['protein'])
            
            # Select random but appropriate ingredient
            if available_items:
                selected_item = random.choice(available_items[:3])  # Choose from top 3 appropriate options
                ingredients[category] = selected_item
        
        return ingredients
    
    @staticmethod
    def calculate_nutrition(ingredients):
        """Calculate total nutrition for the meal"""
        
        total_calories = 0
        total_protein = 0
        total_carbs = 0
        total_fat = 0
        total_cost = 0
        
        for category, item in ingredients.items():
            nutrition = AIMealGenerator.FOOD_DATABASE[category][item]
            # Base portion sizes
            portion_multiplier = 1.0
            
            total_calories += nutrition['calories'] * portion_multiplier
            total_protein += nutrition['protein'] * portion_multiplier
            total_carbs += nutrition['carbs'] * portion_multiplier
            total_fat += nutrition['fat'] * portion_multiplier
            total_cost += nutrition['cost'] * portion_multiplier
        
        return {
            'calories': int(total_calories),
            'protein': int(total_protein),
            'carbs': int(total_carbs),
            'fat': int(total_fat),
            'cost': round(total_cost, 2)
        }
    
    @staticmethod
    def adjust_portions(nutrition, daily_calories, meal_type):
        """Adjust portions based on daily calorie needs and meal type"""
        
        # Calorie distribution by meal type
        meal_calorie_ratios = {
            'breakfast': 0.25,
            'lunch': 0.35,
            'dinner': 0.40
        }
        
        target_calories = daily_calories * meal_calorie_ratios.get(meal_type, 0.33)
        current_calories = nutrition['calories']
        
        if current_calories > 0:
            adjustment_ratio = target_calories / current_calories
            
            # Apply reasonable bounds to adjustment
            adjustment_ratio = max(0.7, min(adjustment_ratio, 1.3))
            
            nutrition['calories'] = int(nutrition['calories'] * adjustment_ratio)
            nutrition['protein'] = int(nutrition['protein'] * adjustment_ratio)
            nutrition['carbs'] = int(nutrition['carbs'] * adjustment_ratio)
            nutrition['fat'] = int(nutrition['fat'] * adjustment_ratio)
            nutrition['cost'] = round(nutrition['cost'] * adjustment_ratio, 2)
        
        return nutrition
    
    @staticmethod
    def generate_description(template, ingredients):
        """Generate creative meal description"""
        
        description_template = random.choice(template['description_templates'])
        
        # Map ingredient categories to readable names
        ingredient_names = {
            'proteins': {
                'chicken_breast': 'chicken breast', 'salmon': 'salmon', 'tofu': 'tofu',
                'lentils': 'lentils', 'eggs': 'eggs', 'greek_yogurt': 'Greek yogurt'
            },
            'carbs': {
                'quinoa': 'quinoa', 'brown_rice': 'brown rice', 'sweet_potato': 'sweet potato',
                'oats': 'oats', 'whole_wheat_bread': 'whole wheat bread'
            },
            'vegetables': {
                'broccoli': 'broccoli', 'spinach': 'spinach', 'bell_peppers': 'bell peppers',
                'carrots': 'carrots', 'tomatoes': 'tomatoes'
            },
            'fruits': {
                'berries': 'mixed berries', 'apple': 'apple', 'banana': 'banana'
            },
            'fats': {
                'avocado': 'avocado', 'almonds': 'almonds', 'olive_oil': 'olive oil'
            }
        }
        
        # Replace placeholders with actual ingredients
        description = description_template
        for category, item in ingredients.items():
            readable_name = ingredient_names[category].get(item, item)
            description = description.replace(f'{{{category}}}', readable_name)
        
        return description.capitalize()
    
    @staticmethod
    def generate_meal_name(meal_type, ingredients, profile_analysis):
        """Generate creative meal name"""
        
        protein = ingredients.get('proteins', '')
        main_ingredient = protein if protein else list(ingredients.values())[0] if ingredients else ''
        
        # Creative name components
        cooking_styles = ['Grilled', 'Roasted', 'Baked', 'Steamed', 'Sauteed', 'Fresh']
        descriptors = ['Power', 'Delight', 'Fusion', 'Harmony', 'Vitality', 'Essence']
        seasonal = ['Summer', 'Winter', 'Spring', 'Autumn'] if random.random() > 0.7 else ['']
        
        style = random.choice(cooking_styles)
        descriptor = random.choice(descriptors)
        season = random.choice(seasonal)
        
        # Convert ingredient to readable name
        ingredient_names = {
            'chicken_breast': 'Chicken', 'salmon': 'Salmon', 'tofu': 'Tofu',
            'lentils': 'Lentil', 'quinoa': 'Quinoa', 'sweet_potato': 'Sweet Potato'
        }
        
        main_name = ingredient_names.get(main_ingredient, main_ingredient.replace('_', ' ').title())
        
        if season:
            return f"{season} {style} {main_name} {descriptor}"
        else:
            return f"{style} {main_name} {descriptor}"
    
    @staticmethod
    def format_ingredients(ingredients):
        """Format ingredients for display"""
        
        formatted = []
        portion_sizes = {
            'proteins': '150g', 'carbs': '100g', 'vegetables': '100g', 
            'fruits': '100g', 'fats': '30g'
        }
        
        for category, item in ingredients.items():
            readable_name = item.replace('_', ' ').title()
            portion = portion_sizes.get(category, '100g')
            formatted.append(f"{readable_name} ({portion})")
        
        return formatted
    
    @staticmethod
    def generate_prep_time(ingredients):
        """Generate realistic prep time based on ingredients"""
        
        base_time = 15  # minutes
        complexity_bonus = len(ingredients) * 3
        
        total_time = base_time + complexity_bonus
        
        # Round to nearest 5 minutes
        total_time = ((total_time + 4) // 5) * 5
        
        return f"{total_time} minutes"
    
    @staticmethod
    def generate_snacks(profile_analysis):
        """Generate personalized snacks"""
        
        snack_options = [
            {
                'name': 'Protein Power Bites',
                'calories': 180,
                'description': 'Energy-boosting snack with protein and healthy fats',
                'ingredients': ['Greek yogurt (150g)', 'Mixed nuts (30g)']
            },
            {
                'name': 'Fruit & Nut Mix',
                'calories': 160,
                'description': 'Natural sweetness with crunchy nuts',
                'ingredients': ['Apple slices', 'Almonds (25g)']
            },
            {
                'name': 'Veggie Sticks with Hummus',
                'calories': 140,
                'description': 'Low-calorie crunch with plant protein',
                'ingredients': ['Carrot sticks', 'Cucumber slices', 'Hummus (50g)']
            },
            {
                'name': 'Berry Yogurt Parfait',
                'calories': 120,
                'description': 'Antioxidant-rich berries with creamy yogurt',
                'ingredients': ['Mixed berries (100g)', 'Greek yogurt (100g)']
            }
        ]
        
        # Select snacks based on profile
        if profile_analysis['protein_preference'] == 'high':
            selected_snacks = [snack_options[0], snack_options[3]]  # High protein options
        elif profile_analysis['carb_preference'] == 'low':
            selected_snacks = [snack_options[1], snack_options[2]]  # Lower carb options
        else:
            selected_snacks = random.sample(snack_options, 2)
        
        return selected_snacks