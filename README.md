# InventoryPro – Inventory Management System

InventoryPro is a web-based inventory management application built with Python and Flask. It helps businesses manage products, monitor stock movements, organize suppliers and categories, and generate inventory reports.

## Features

- **Dashboard:** View key inventory statistics, stock alerts, and recent activity.
- **Product Management:** Add, edit, view, search, and delete products.
- **Stock Management:** Record incoming and outgoing stock movements.
- **Stock History:** Track inventory transactions and movement records.
- **Low Stock Alerts:** Identify products that have reached their reorder levels.
- **Out-of-Stock Alerts:** Identify products with zero available stock.
- **Category Management:** Create, update, and manage product categories.
- **Supplier Management:** Maintain supplier information and link suppliers to products.
- **Reports:** Generate and export inventory reports in PDF and Excel formats.
- **Barcode Generation:** Generate product barcodes.
- **QR Code Generation:** Generate QR codes for products.
- **Product Labels:** Generate printable product labels.
- **Business Settings:** Manage business information and application settings.
- **Stock Validation:** Prevent stock-out transactions that exceed available inventory.

## Technologies Used

- Python
- Flask
- SQLite
- HTML5
- CSS3
- JavaScript
- Chart.js

## Project Structure

```text
inventory-management-system/
│
├── app.py
├── database.py
├── README.md
│
├── templates/
│   ├── dashboard.html
│   ├── products.html
│   ├── stock.html
│   ├── stock_history.html
│   ├── reports.html
│   ├── categories.html
│   ├── suppliers.html
│   ├── settings.html
│   └── sidebar.html
│
├── static/
│   └── css/
│       └── style.css
│
└── venv/
```

*Note: This is a simplified overview of the project structure.*

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
```

### 2. Navigate to the project directory

```bash
cd inventory-management-system
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment

**Windows PowerShell:**

```powershell
venv\Scripts\Activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the application

```bash
python app.py
```

### 7. Open the application

Visit:

```text
http://127.0.0.1:5000
```

## Project Purpose

InventoryPro was developed as a practical portfolio project to demonstrate web application development, database management, inventory operations, and responsive user interface design using Python and Flask.

## Future Improvements

- User authentication and role-based access.
- Advanced inventory analytics.
- Automated inventory notifications.
- Cloud database integration.

---

**InventoryPro – Smarter Inventory Management.**

## 📸 Application Screenshots

### Dashboard
![InventoryPro Dashboard](screenshots/dashboard.png)

### Product Management
![Products](screenshots/products.png)

### Stock Management
![Stock Management](screenshots/stock-management.png)

### Business Analytics & Reports
![Reports](screenshots/reports.png)

### Supplier Management
![Suppliers](screenshots/supplier.png)
