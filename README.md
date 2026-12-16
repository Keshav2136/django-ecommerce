# Django Ecommerce

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)

An ecommerce web application built with Django — product catalog, cart, and order workflows powered by Django's ORM, admin, and templating.

## 🛠️ Tech Stack
- Python
- Django
- HTML / CSS
- SQLite (default) or the database configured in `settings.py`

## 📦 Project Archive
The full source code is provided in `django-ecommerce.zip` in this repository. Download and unzip it to explore or run the project.

## 🚀 Getting Started

### Prerequisites
- Python 3.10 or newer
- pip

### 1. Unzip the project
```bash
unzip django-ecommerce.zip
cd django-ecommerce
```
If the extracted folder has a different name, `cd` into that folder (the one containing `manage.py`).

### 2. Create a virtual environment and install dependencies
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
On Windows, activate with `venv\Scripts\activate`. If there is no `requirements.txt`, install Django directly: `pip install django`.

### 3. Apply migrations
```bash
python manage.py migrate
```

### 4. Run tests
```bash
python manage.py test
```

### 5. Run the development server
```bash
python manage.py runserver
```

### 6. Port
The development server runs on port **8000** by default:

```
http://127.0.0.1:8000/
```
To use a different port, pass it explicitly, for example `python manage.py runserver 8080`.

## 👤 Author
**Keshav Sharma** — Software Engineer
- GitHub: https://github.com/Keshav2136
- Portfolio: https://developer.fluxiondynamic.com
- LinkedIn: https://www.linkedin.com/in/keshav2136
