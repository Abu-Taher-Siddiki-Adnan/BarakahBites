# 🍃 Barakah Bites - AI-Powered Food Waste Reduction Platform

A **Django-based web application** that helps users reduce food waste through intelligent tracking, AI-powered insights, and sustainable meal planning. Developed during a 24-hour hackathon with integrated AI capabilities for food recognition and personalized recommendations.

🔹 **Project Type:** Full-Stack Web Application  
🔹 **Platform:** Web (Responsive Design)  
🔹 **Tech Stack:** Django, Python, Tailwind CSS, OpenAI API, OCR  
🔹 **Project Focus:** Food Waste Reduction, AI Integration, Sustainability  

---

## 📌 Project Overview

**Barakah Bites** is an innovative platform that combines Islamic principles of sustainability with modern AI technology to help households reduce food waste. The app provides intelligent food tracking, expiry alerts, personalized meal planning, and waste reduction insights.

### 🎯 Key Features

### 🤖 AI-Powered Features (My Contribution)
- **AI Food Scanner:** Upload receipts or food images for automatic item extraction using OCR + GPT-4.  
- **Smart Expiry Alerts:** Predicts expiry dates and sends proactive notifications.  
- **Personalized Meal Plans:** AI-generated meal plans based on household profiles.  
- **Waste Prediction:** Machine learning algorithms detect food waste patterns.  

### 📱 Core Functionality
- Food Inventory Management  
- Household Profile System  
- Smart Recipe Suggestions  
- Waste Analytics Dashboard  
- Sustainable Food Education Library  

---

## 🛠 Technologies Used

### **Backend**
- Django 5.2.8  
- Python 3.13.5  
- SQLite (Dev)  
- OpenAI GPT-4, Custom OCR  
- Django Auth System  

### **Frontend**
- Tailwind CSS  
- Font Awesome  
- Vanilla JS (ES6+)  
- Responsive UI Design  

### **APIs & Services**
- OpenAI API  
- OCR.space API  
- Custom AI Models  

---

## 🚀 Quick Start

### **Prerequisites**
- Python 3.8+  
- Django 5.2+  
- OpenAI API Key  

### **Installation**

1. **Clone the repository**
```bash
git clone https://github.com/Abu-Taher-Siddiki-Adnan/barakah-bites.git
cd barakah-bites
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
cp .env.example .env
```
Add your OpenAI key inside **.env**.

5. **Apply migrations**
```bash
python manage.py migrate
```

6. **Create admin user**
```bash
python manage.py createsuperuser
```

7. **Start server**
```bash
python manage.py runserver
```

Visit: **http://127.0.0.1:8000**

---

## 🎯 AI Integration Highlights

### **Food Recognition Pipeline**
```
1. Image Upload → OCR Processing → Text Extraction
2. GPT-4 Food Identification → Structured Output
3. Category Classification → Shelf Life Estimation
4. Inventory Integration → Alerts Setup
```

### **Personalized Meal Planning**
- BMR, calorie & macro calculations  
- Household member dietary profiles  
- Halal/vegan/vegetarian considerations  
- Budget-optimized ingredient selection  

### **Smart Alert System**
- 7-day expiry warnings  
- Recipe suggestions based on expiring items  
- AI consumption analytics  

---

## 📁 Project Structure

```
barakah-bites/
├── core/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── services/
│   │   ├── ai_meal_generator.py
│   │   ├── meal_planner.py
│   │   └── alerts_service.py
│   └── templates/
├── media/uploads/
├── requirements.txt
└── manage.py
```

---

## 🎨 Features Demo

### **AI Food Scanner**
- Recognizes items from receipts/photos  
- Auto-categorizes & estimates expiry  

### **Smart Dashboard**
- Inventory overview  
- Expiry alerts  
- Waste reduction insights  

### **Household Management**
- Family profiles  
- Personalized nutrition data  
- Tailored meal plans  

### **Sustainable Insights**
- Food waste analytics  
- Cost savings  
- Environmental impact metrics  

---

## 🔮 Future Enhancements
- Mobile App (React Native)  
- Grocery API Integration  
- Community Food Sharing  
- Advanced AI Waste Forecasting  
- IoT Smart Fridge Integration  

---

## 👥 Team Contribution

### **My Role: AI Integration Specialist**
- Designed AI food recognition pipeline  
- Built meal planning algorithms  
- Developed smart alert system  
- Integrated OpenAI GPT-4  
- OCR-based receipt scanning  

### **Team Members**
- Backend Devs: Models, DB, Auth  
- Frontend Devs: UI/UX, Templates  
- AI Specialist (Me): ML + AI Services  

---

## 🌱 Sustainable Impact

Aligned with:

- **SDG 12:** Responsible Consumption  
- **SDG 13:** Climate Action  
- **SDG 2:** Zero Hunger  
- **SDG 11:** Sustainable Communities  

---

## 📞 Contact & Links

[GitHub Profile](https://github.com/Abu-Taher-Siddiki-Adnan)  
[LinkedIn](https://www.linkedin.com/in/abu-taher-siddiki-adnan/)  
[Portfolio](https://your-portfolio-link.com)

---

### 🍃 *"Eat from the good things We have provided for you."* — Quran 2:172  
**Join us in reducing food waste—and increasing barakah in every bite!** 🌟
