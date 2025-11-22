from .ai_meal_generator import AIMealGenerator

class MealPlanService:
    """Service for generating personalized meal plans"""
    
    @staticmethod
    def calculate_per_person_budget(user, household_member):
        """
        Calculate weekly budget per person based on user's total budget
        """
        try:
            total_budget = float(user.budget_range or 100)
            household_size = user.household_size or 1
            
            per_person_budget = total_budget / max(household_size, 1)
            
            # Store calculated budget for AI generator
            household_member.calculated_budget = per_person_budget
            
            return max(per_person_budget, 20.0)
            
        except (AttributeError, TypeError, ValueError):
            return 50.0
    
    @staticmethod
    def generate_meal_plan(household_member, weekly_budget):
        """
        Generate AI-powered personalized meal plan
        """
        try:
            print(f"DEBUG: Generating AI-powered meal plan for {household_member.name}")
            
            # Use AI generator for personalized meals
            meal_plan = AIMealGenerator.generate_personalized_meal_plan(household_member, weekly_budget)
            
            member_info = {
                'name': household_member.name,
                'age': household_member.age,
                'bmi': getattr(household_member, 'bmi', 22.5),
                'bmi_category': getattr(household_member, 'bmi_category', 'Normal weight'),
                'daily_calorie_needs': getattr(household_member, 'daily_calorie_needs', 2000),
                'weekly_budget': weekly_budget,
                'activity_level': getattr(household_member, 'activity_level', 'moderate'),
                'dietary_restrictions': getattr(household_member, 'dietary_restrictions', 'none')
            }
            
            # Calculate nutrition summary
            total_calories = sum(meal['calories'] for meal_type, meal in meal_plan.items() if meal_type != 'snacks')
            total_calories += sum(snack['calories'] for snack in meal_plan.get('snacks', []))
            
            return {
                'success': True,
                'meal_plan': meal_plan,
                'member_info': member_info,
                'nutrition_summary': {
                    'total_calories': total_calories,
                    'protein_grams': sum(meal['protein'] for meal_type, meal in meal_plan.items() if meal_type != 'snacks'),
                    'carbs_grams': sum(meal['carbs'] for meal_type, meal in meal_plan.items() if meal_type != 'snacks'),
                    'fat_grams': sum(meal['fat'] for meal_type, meal in meal_plan.items() if meal_type != 'snacks')
                },
                'shopping_list': MealPlanService.generate_shopping_list(meal_plan),
                'source': 'ai_generator'
            }
            
        except Exception as e:
            print(f"DEBUG: AI meal plan generation failed: {str(e)}")
            import traceback
            traceback.print_exc()
            
            # Fallback to basic meal plan
            return MealPlanService.get_fallback_meal_plan(household_member, weekly_budget)
    
    @staticmethod
    def generate_shopping_list(meal_plan):
        """Generate shopping list from meal plan ingredients"""
        all_ingredients = []
        
        # Collect ingredients from all meals
        for meal_type, meal_data in meal_plan.items():
            if meal_type == 'snacks':
                for snack in meal_data:
                    all_ingredients.extend(snack['ingredients'])
            else:
                all_ingredients.extend(meal_data['ingredients'])
        
        # Remove duplicates and return
        return list(dict.fromkeys(all_ingredients))
    
    @staticmethod
    def get_fallback_meal_plan(household_member, weekly_budget):
        """Fallback meal plan if AI generation fails"""
        from .ai_meal_generator import AIMealGenerator
        
        # Try simple AI generation as fallback
        try:
            basic_analysis = AIMealGenerator.analyze_member_profile(household_member)
            meal_plan = {
                'breakfast': AIMealGenerator.generate_meal('breakfast', basic_analysis),
                'lunch': AIMealGenerator.generate_meal('lunch', basic_analysis),
                'dinner': AIMealGenerator.generate_meal('dinner', basic_analysis),
                'snacks': AIMealGenerator.generate_snacks(basic_analysis)
            }
            
            member_info = {
                'name': household_member.name,
                'age': household_member.age,
                'weekly_budget': weekly_budget
            }
            
            return {
                'success': True,
                'meal_plan': meal_plan,
                'member_info': member_info,
                'source': 'ai_fallback'
            }
            
        except Exception as e:
            # Ultimate fallback
            return {
                'success': False,
                'error': str(e),
                'meal_plan': {
                    'breakfast': {'name': 'Custom Oatmeal', 'description': 'Personalized breakfast', 'calories': 400},
                    'lunch': {'name': 'Balanced Lunch', 'description': 'Personalized lunch', 'calories': 600},
                    'dinner': {'name': 'Healthy Dinner', 'description': 'Personalized dinner', 'calories': 700},
                    'snacks': [{'name': 'Personalized Snack', 'calories': 150}]
                },
                'member_info': {
                    'name': household_member.name,
                    'age': household_member.age
                },
                'source': 'ultimate_fallback'
            }