import requests
import json
import base64
import re
from django.conf import settings
from django.core.files.storage import default_storage
from django.utils import timezone
import openai  # Add this import

# Use relative imports
from .models import ImageUpload, ProcessedFoodItem, FoodItem

class OCRService:
    """Service for OCR processing using free APIs"""
    
    @staticmethod
    def process_image_with_ocr(image_path):
        """
        Process image using OCR.space free API
        """
        try:
            # Read image file
            with default_storage.open(image_path, 'rb') as image_file:
                image_data = image_file.read()
            
            # Convert to base64
            base64_image = base64.b64encode(image_data).decode('utf-8')
            
            # OCR.space API
            api_url = "https://api.ocr.space/parse/image"
            api_key = getattr(settings, 'OCR_SPACE_API_KEY', 'helloworld')
            
            payload = {
                'base64Image': f'data:image/jpeg;base64,{base64_image}',
                'apikey': api_key,
                'language': 'eng',
            }
            
            response = requests.post(api_url, data=payload)
            result = response.json()
            
            if result.get('IsErroredOnProcessing'):
                error_message = result.get('ErrorMessage', 'Unknown OCR error')
                return None, f"OCR processing failed: {error_message}"
            
            parsed_results = result.get('ParsedResults', [])
            if parsed_results:
                extracted_text = parsed_results[0].get('ParsedText', '')
                # FIX: Return as dictionary for consistency
                return {
                    'text': extracted_text,
                    'confidence': parsed_results[0].get('FileParseExitCode', 0),
                    'word_count': len(extracted_text.split()),
                    'raw_result': result  # Keep raw result for debugging
                }, None
            else:
                return None, "No text found in image"
                
        except Exception as e:
            return None, f"OCR processing error: {str(e)}"


class AIService:
    """Service for AI processing using OpenAI GPT"""
    
    @staticmethod
    def process_image_upload(image_upload):
        """
        Complete processing pipeline - FIXED VERSION
        """
        try:
            print(f"Starting processing for upload {image_upload.id}")
            
            image_upload.processing_status = 'processing'
            image_upload.save()
            
            # Step 1: OCR
            print("Starting OCR...")
            ocr_result, ocr_error = OCRService.process_image_with_ocr(image_upload.image.path)
            if ocr_error:
                raise Exception(f"OCR failed: {ocr_error}")
            
            # Extract text from OCR result
            if isinstance(ocr_result, dict):
                extracted_text = ocr_result.get('text', '')
            else:
                extracted_text = str(ocr_result)
            
            image_upload.processed_text = extracted_text
            image_upload.save()
            print(f"OCR extracted: {extracted_text[:200]}...")
            
            # Step 2: Food extraction - FIXED METHOD CALL
            print("Starting food extraction...")
            food_items, ai_error = AIService.extract_food_items_from_text(extracted_text)
            
            if ai_error:
                print(f"AI extraction error: {ai_error}")
                # Fallback to rule-based filtering
                food_items = SimpleFoodFilter.advanced_filter(extracted_text)
            
            print(f"Found {len(food_items) if food_items else 0} food items")
            
            # Step 3: Create objects
            processed_items = []
            if food_items:
                for item_data in food_items:
                    try:
                        # Enhance shelf life
                        item_data = SimpleFoodFilter.enhance_shelf_life(item_data)
                        
                        processed_item = ProcessedFoodItem(
                            image_upload=image_upload,
                            name=item_data['name'],
                            category=item_data['category'],
                            quantity=float(item_data['quantity']),
                            shelf_life_days=int(item_data['shelf_life_days']),
                            confidence=float(item_data['confidence'])
                        )
                        processed_item.save()
                        processed_items.append(processed_item)
                        print(f"Added: {item_data['name']}")
                        
                    except Exception as e:
                        print(f"Error creating processed item {item_data}: {e}")
                        continue
            
            image_upload.processing_status = 'completed'
            image_upload.processed_at = timezone.now()
            image_upload.save()
            
            return processed_items, None
            
        except Exception as e:
            print(f"Processing error: {e}")
            image_upload.processing_status = 'failed'
            image_upload.save()
            return None, f"Processing error: {str(e)}"

    @staticmethod
    def extract_food_items_from_text(text):
        """
        Main method to extract food items - tries OpenAI first, then fallback
        """
        # Try OpenAI first if available
        openai_key = getattr(settings, 'OPENAI_API_KEY', '')
        if openai_key:
            print("Using OpenAI for food extraction...")
            return AIService.extract_food_items_with_openai(text)
        else:
            print("Using advanced rule-based filtering...")
            return SimpleFoodFilter.advanced_filter(text), None

    @staticmethod
    def extract_food_items_with_openai(text):
        """
        Use OpenAI GPT to extract food items from OCR text
        """
        try:
            api_key = getattr(settings, 'OPENAI_API_KEY', '')
            if not api_key:
                print("No OpenAI API key, using fallback")
                return SimpleFoodFilter.advanced_filter(text), None
            
            # Initialize OpenAI client
            client = openai.OpenAI(api_key=api_key)
            
            prompt = f"""
            Extract food items from this receipt or food label text. Return ONLY a valid JSON array.

            TEXT:
            {text}

            RULES:
            - Extract ONLY food and beverage items
            - Ignore non-food items, prices, totals, taxes, dates
            - Standardize names (e.g., "Apple" not "APPLES")
            - Estimate reasonable quantities
            - Categorize properly

            CATEGORIES: fruit, vegetable, dairy, meat, grain, beverage, snack, other

            FORMAT:
            [
                {{
                    "name": "standardized food name",
                    "category": "category",
                    "quantity": 1,
                    "shelf_life_days": 7,
                    "confidence": 0.9
                }}
            ]

            Return ONLY the JSON array, no other text.
            """
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a food extraction expert. Always return valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            
            response_text = response.choices[0].message.content.strip()
            print(f"OpenAI Response: {response_text}")
            
            # Clean response
            response_text = AIService.clean_ai_response(response_text)
            
            # Parse JSON
            try:
                food_items = json.loads(response_text)
                if not isinstance(food_items, list):
                    print(f"Warning: Expected list but got {type(food_items)}")
                    food_items = []
                return food_items, None
            except json.JSONDecodeError as e:
                print(f"JSON parse error: {e}")
                # Fallback to rule-based
                return SimpleFoodFilter.advanced_filter(text), None
                
        except Exception as e:
            print(f"OpenAI processing error: {e}")
            # Fallback to advanced filtering
            return SimpleFoodFilter.advanced_filter(text), None

    @staticmethod
    def clean_ai_response(response_text):
        """Clean AI response"""
        # Remove code blocks
        if response_text.startswith('```json'):
            response_text = response_text[7:]
        if response_text.endswith('```'):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        # Extract JSON array
        json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
        if json_match:
            response_text = json_match.group(0)
        
        return response_text
    
    
class SimpleFoodFilter:
    """Advanced rule-based food filter"""
    
    @staticmethod
    def food_database():
        """Comprehensive food database with categories and shelf life"""
        return {
            'fruit': {
                'apple': 14, 'banana': 5, 'orange': 14, 'grape': 7, 'strawberry': 3,
                'blueberry': 5, 'melon': 7, 'pineapple': 5, 'mango': 7, 'peach': 4,
                'pear': 10, 'kiwi': 14, 'lemon': 21, 'lime': 21, 'avocado': 5
            },
            'vegetable': {
                'potato': 30, 'onion': 30, 'garlic': 60, 'carrot': 21, 'tomato': 7,
                'lettuce': 5, 'spinach': 4, 'broccoli': 7, 'cauliflower': 7,
                'cabbage': 14, 'celery': 14, 'cucumber': 7, 'bell pepper': 7
            },
            'dairy': {
                'milk': 7, 'cheese': 21, 'yogurt': 14, 'butter': 30, 'egg': 28,
                'cream': 7, 'curd': 7, 'paneer': 5
            },
            'meat': {
                'chicken': 3, 'beef': 4, 'pork': 4, 'fish': 2, 'mutton': 4,
                'lamb': 4, 'turkey': 3, 'seafood': 2, 'prawn': 2
            },
            'grain': {
                'bread': 7, 'rice': 365, 'pasta': 365, 'cereal': 90, 'flour': 180,
                'oat': 180, 'wheat': 365, 'noodle': 365, 'biscuit': 30
            },
            'beverage': {
                'water': 365, 'juice': 30, 'soda': 180, 'coffee': 365, 'tea': 365,
                'milk': 7, 'soft drink': 180, 'energy drink': 180
            },
            'snack': {
                'chip': 60, 'cookie': 45, 'cracker': 90, 'chocolate': 180,
                'nut': 90, 'popcorn': 60, 'biscuit': 45, 'cake': 5
            },
            'other': {
                'oil': 365, 'sauce': 180, 'spice': 365, 'vinegar': 365,
                'honey': 365, 'salt': 365, 'sugar': 365, 'ketchup': 180
            }
        }
    
    @staticmethod
    def advanced_filter(text):
        """Advanced rule-based food extraction"""
        food_items = []
        words = text.lower().split()
        
        food_db = SimpleFoodFilter.food_database()
        
        # Common quantity patterns
        quantity_patterns = [
            r'(\d+)\s*(kg|kilo|kilogram)',
            r'(\d+)\s*(g|gram)',
            r'(\d+)\s*(l|liter|litre)',
            r'(\d+)\s*(ml|milliliter)',
            r'(\d+)\s*(pack|pkt|piece|pc)',
            r'(\d+)x',
            r'\b(\d+)\s*$'
        ]
        
        i = 0
        while i < len(words):
            word = words[i]
            found = False
            
            # Check each category
            for category, items in food_db.items():
                for food_name, shelf_life in items.items():
                    if food_name in word:
                        # Look for quantity
                        quantity = 1.0
                        # Check previous words for quantity
                        if i > 0:
                            prev_word = words[i-1]
                            for pattern in quantity_patterns:
                                match = re.search(pattern, prev_word)
                                if match:
                                    try:
                                        quantity = float(match.group(1))
                                        # Convert units if needed
                                        if match.group(2) in ['kg', 'kilo', 'kilogram']:
                                            quantity *= 1000  # Convert to grams
                                    except:
                                        quantity = 1.0
                        
                        food_items.append({
                            'name': food_name.title(),
                            'category': category,
                            'quantity': quantity,
                            'shelf_life_days': shelf_life,
                            'confidence': 0.8
                        })
                        found = True
                        break
                if found:
                    break
            
            i += 1
        
        # If no specific items found, use basic keyword matching
        if not food_items:
            food_items = SimpleFoodFilter.basic_filter(text)
        
        return food_items
    
    @staticmethod
    def basic_filter(text):
        """Basic keyword-based filtering"""
        food_items = []
        words = text.lower().split()
        
        keyword_categories = {
            'fruit': ['apple', 'banana', 'orange', 'grape', 'berry', 'melon', 'mango', 'fruit'],
            'vegetable': ['potato', 'tomato', 'onion', 'carrot', 'lettuce', 'spinach', 'broccoli', 'vegetable'],
            'dairy': ['milk', 'cheese', 'yogurt', 'butter', 'cream', 'egg', 'dairy'],
            'meat': ['chicken', 'beef', 'pork', 'fish', 'meat', 'lamb', 'turkey', 'mutton'],
            'grain': ['bread', 'rice', 'pasta', 'cereal', 'flour', 'oat', 'wheat', 'grain'],
            'beverage': ['water', 'juice', 'soda', 'coffee', 'tea', 'milk', 'drink', 'beverage'],
            'snack': ['chip', 'cookie', 'cracker', 'chocolate', 'nut', 'popcorn', 'snack', 'biscuit']
        }
        
        for word in words:
            for category, keywords in keyword_categories.items():
                for keyword in keywords:
                    if keyword in word:
                        food_items.append({
                            'name': word.title(),
                            'category': category,
                            'quantity': 1.0,
                            'shelf_life_days': 7,
                            'confidence': 0.6
                        })
                        break
        
        return food_items
    
    @staticmethod
    def enhance_shelf_life(item_data):
        """Enhance shelf life based on food database"""
        food_db = SimpleFoodFilter.food_database()
        category = item_data['category']
        name_lower = item_data['name'].lower()
        
        if category in food_db:
            for food_name, shelf_life in food_db[category].items():
                if food_name in name_lower:
                    item_data['shelf_life_days'] = shelf_life
                    item_data['confidence'] = min(0.95, item_data['confidence'] + 0.1)
                    break
        
        return item_data