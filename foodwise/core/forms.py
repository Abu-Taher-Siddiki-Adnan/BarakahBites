from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError
from django.db.models import Sum
from .models import CustomUser, UserFoodLog, Inventory, ImageUpload, HouseholdMember

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    
    # Division choices
    DIVISION_CHOICES = [
        ('', 'Select Division'),
        ('Dhaka', 'Dhaka'),
        ('Chattogram', 'Chattogram'),
        ('Rajshahi', 'Rajshahi'),
        ('Khulna', 'Khulna'),
        ('Barishal', 'Barishal'),
        ('Sylhet', 'Sylhet'),
        ('Rangpur', 'Rangpur'),
        ('Mymensingh', 'Mymensingh'),
    ]
    
    division = forms.ChoiceField(choices=DIVISION_CHOICES, required=False)
    district = forms.CharField(required=False)
    
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'password1', 'password2', 
                 'first_name', 'last_name', 'household_size', 
                 'dietary_preferences', 'division', 'district', 'budget_range')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name not in ['division', 'district']:
                field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500'

class CustomUserChangeForm(UserChangeForm):
    # Division choices
    DIVISION_CHOICES = [
        ('', 'Select Division'),
        ('Dhaka', 'Dhaka'),
        ('Chattogram', 'Chattogram'),
        ('Rajshahi', 'Rajshahi'),
        ('Khulna', 'Khulna'),
        ('Barishal', 'Barishal'),
        ('Sylhet', 'Sylhet'),
        ('Rangpur', 'Rangpur'),
        ('Mymensingh', 'Mymensingh'),
    ]
    
    division = forms.ChoiceField(choices=DIVISION_CHOICES, required=False)
    district = forms.CharField(required=False)
    
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'household_size', 
                 'dietary_preferences', 'division', 'district', 'budget_range')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name not in ['division', 'district']:
                field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500'

class FoodLogForm(forms.ModelForm):
    class Meta:
        model = UserFoodLog
        fields = ['food_item', 'quantity', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Any additional notes...'}),
            'quantity': forms.NumberInput(attrs={
                'placeholder': '1.0',
                'step': '0.001',
                'min': '0.001'
            }),
        }
        
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500'
        
        self.fields['quantity'].initial = 1.0

    def clean(self):
        cleaned_data = super().clean()
        food_item = cleaned_data.get('food_item')
        quantity = cleaned_data.get('quantity')
        
        if self.user and food_item and quantity:
            # Check if item exists in inventory with sufficient quantity
            total_available = Inventory.objects.filter(
                user=self.user,
                food_item=food_item,
                was_wasted=False,
                quantity__gt=0
            ).aggregate(total=Sum('quantity'))['total'] or 0
            
            if float(quantity) > float(total_available):
                raise ValidationError(
                    f"Not enough {food_item.name} in inventory. "
                    f"Available: {total_available:.3f}, Requested: {quantity}"
                )
        
        return cleaned_data

class InventoryForm(forms.ModelForm):
    class Meta:
        model = Inventory
        fields = ['food_item', 'quantity', 'expiry_date']
        widgets = {
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
            'quantity': forms.NumberInput(attrs={
                'step': '0.001',
                'min': '0.001',
                'placeholder': '1.0'
            }),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500'

class ImageUploadForm(forms.ModelForm):
    class Meta:
        model = ImageUpload
        fields = ['image', 'description', 'associated_inventory', 'associated_food_log']
        
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if user:
            self.fields['associated_inventory'].queryset = Inventory.objects.filter(user=user)
            self.fields['associated_food_log'].queryset = UserFoodLog.objects.filter(user=user)
        
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500'



class HouseholdMemberForm(forms.ModelForm):
    class Meta:
        model = HouseholdMember
        fields = ['name', 'age', 'gender', 'height', 'weight']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Full Name'}),
            'age': forms.NumberInput(attrs={'placeholder': 'Age in years', 'min': 1, 'max': 120}),
            'height': forms.NumberInput(attrs={'placeholder': 'Height in cm', 'step': '0.1', 'min': 50, 'max': 250}),
            'weight': forms.NumberInput(attrs={'placeholder': 'Weight in kg', 'step': '0.1', 'min': 10, 'max': 300}),
        }
        
    def _init_(self, *args, **kwargs):
        super()._init_(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500'