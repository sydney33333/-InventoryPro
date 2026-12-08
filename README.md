# InventoryPro – Inventory Management System

**A modern, web-based inventory management system built with Python and Flask.**

InventoryPro helps businesses manage products, monitor stock levels, track inventory movements, organize suppliers and categories, and generate useful inventory reports through a centralized dashboard.

## Live Demo

**[Launch InventoryPro](https://inventory-pro-ruddy-five.vercel.app/)**

## Key Features

### Dashboard
- View total products and stock quantities.
- Monitor low-stock and out-of-stock items.
- View inventory distribution and recent activity.
- Access important inventory information from one dashboard.

### Product Management
- Add, view, search, edit, and delete products.
- Organize products by category and supplier.
- Generate product barcodes and QR codes.
- Create printable product labels.

### Stock Management
- Record incoming and outgoing stock movements.
- Track inventory transactions.
- Validate stock quantities before processing reductions.
- Prevent transactions that exceed available stock.

### Stock History
- Review previous stock movements.
- Track inventory changes and transaction records.

### Categories and Suppliers
- Create, edit, and delete product categories.
- Maintain supplier information.
- Associate suppliers with products.

### Reports and Analytics
- Generate inventory reports.
- Export reports in PDF and Excel formats.
- Identify low-stock and out-of-stock products.

### Business Settings
- Manage business information and application settings.

### Authentication and Navigation
- Administrator login and logout.
- Protected application pages.
- Responsive navigation for mobile devices.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| PostgreSQL (Neon) | Database management |
| HTML5 | Page structure |
| CSS3 | Styling and responsive layouts |
| JavaScript | Interactive functionality |
| Chart.js | Dashboard visualizations |
| Vercel | Application deployment |

## Project Structure

```text
inventory-management-system/
│
├── app.py
├── database.py
├── requirements.txt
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
git clone https://github.com/sydney33333/-InventoryPro.git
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

### 6. Configure the database

Configure your PostgreSQL database connection using the environment settings required by the application.

### 7. Run the application

```bash
python app.py
```

### 8. Open the application

Visit:

```text
http://127.0.0.1:5000
```

## Application Screenshots

Screenshots of the application can be found in the `screenshots/` directory.

### Dashboard

![InventoryPro Dashboard](screenshots/dashboard.png)

### Product Management

![Product Management](screenshots/products.png)

### Stock Management

![Stock Management](screenshots/stock-management.png)

### Reports and Analytics

![Inventory Reports](screenshots/reports.png)

### Supplier Management

![Supplier Management](screenshots/supplier.png)

## Deployment

InventoryPro is deployed on **Vercel**, with a **Neon PostgreSQL** database.

Live application: https://inventory-pro-ruddy-five.vercel.app/

## Project Purpose

InventoryPro was developed as a practical portfolio project to demonstrate:

- Full-stack web application development.
- Python and Flask backend development.
- Relational database integration.
- CRUD operations and inventory management.
- Authentication and application security.
- Responsive user interface design.
- Data visualization and report generation.
- Application deployment.

## Future Improvements

- Role-based access for multiple employees.
- Automated low-stock notifications.
- Advanced inventory analytics.
- Additional business performance insights.

## Repository

[View InventoryPro Source Code on GitHub](https://github.com/sydney33333/-InventoryPro.git)

---

**InventoryPro – Smarter Inventory Management.**
