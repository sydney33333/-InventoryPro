import sqlite3
import psycopg
import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_file, session
import hmac
import hashlib
from database import initialize_db, get_db_connection
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
import qrcode
import barcode
from barcode.writer import ImageWriter

app = Flask(__name__)
if os.environ.get("VERCEL") and not os.environ.get("SECRET_KEY"):
    raise RuntimeError(
        "SECRET_KEY is missing. Configure it in Vercel environment variables."
    )

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "inventorypro-local-development-key"
)
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "inventorypro-local-development-key"
)
def verify_admin_password(password, stored_hash):
    try:
        method, salt, expected_hash = stored_hash.split("$", 2)

        if method != "pbkdf2:sha256:1000000":
            return False

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            1000000
        ).hex()

        return hmac.compare_digest(actual_hash, expected_hash)

    except (ValueError, AttributeError):
        return False
@app.before_request
def require_login():
    allowed_endpoints = ("login", "static")

    if request.endpoint in allowed_endpoints:
        return

    if not session.get("logged_in"):
        return redirect(url_for("login", next=request.path))


# BUSINESS SETTINGS AVAILABLE TO ALL TEMPLATES
@app.context_processor
def inject_business_settings():
    conn = get_db_connection()

    business = conn.execute(
        "SELECT business_name, currency FROM settings WHERE id = 1"
    ).fetchone()

    conn.close()

    return dict(business=business)

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin_username = os.environ.get("ADMIN_USERNAME")
        password_hash = os.environ.get("ADMIN_PASSWORD_HASH", "").strip()

        if (
            admin_username
            and password_hash
            and hmac.compare_digest(username, admin_username)
           and verify_admin_password(password, password_hash)
        ):
            session.clear()
            session["logged_in"] = True
            session["username"] = username

            next_url = request.form.get("next", "")

            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)

            return redirect(url_for("dashboard"))

        flash("Invalid username or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# DASHBOARD
@app.route("/")
def dashboard():
    conn = get_db_connection()

    business = conn.execute(
        "SELECT business_name, currency FROM settings WHERE id = 1"
    ).fetchone()

    total_products = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    total_stock = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM products"
    ).fetchone()[0]

    low_stock = conn.execute("""
        SELECT COUNT(*) FROM products
        WHERE quantity > 0 AND quantity <= reorder_level
    """).fetchone()[0]

    out_of_stock = conn.execute(
        "SELECT COUNT(*) FROM products WHERE quantity = 0"
    ).fetchone()[0]

    in_stock = total_products - low_stock - out_of_stock

    low_stock_products = conn.execute("""
        SELECT id, name, sku, quantity, reorder_level
        FROM products
        WHERE quantity > 0 AND quantity <= reorder_level
        ORDER BY quantity ASC
        LIMIT 5
    """).fetchall()

    out_of_stock_products = conn.execute("""
        SELECT id, name, sku, quantity, reorder_level
        FROM products
        WHERE quantity = 0
        ORDER BY name ASC
    """).fetchall()

    inventory_value = conn.execute(
        "SELECT COALESCE(SUM(quantity * buying_price), 0) FROM products"
    ).fetchone()[0]

    recent_products = conn.execute("""
        SELECT name, sku, created_at
        FROM products
        ORDER BY created_at DESC
        LIMIT 5
    """).fetchall()

    recent_movements = conn.execute("""
        SELECT
            products.name,
            stock_movements.movement_type,
            stock_movements.quantity,
            stock_movements.notes,
            stock_movements.created_at
        FROM stock_movements
        JOIN products
        ON stock_movements.product_id = products.id
        ORDER BY stock_movements.created_at DESC
        LIMIT 5
    """).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        total_products=total_products,
        total_stock=total_stock,
        low_stock=low_stock,
        out_of_stock=out_of_stock,
        in_stock=in_stock,
        inventory_value=inventory_value,
        business=business,
        recent_products=recent_products,
        recent_movements=recent_movements,
        low_stock_products=low_stock_products,
        out_of_stock_products=out_of_stock_products
    )


# PRODUCTS
@app.route("/products")
def products():
    search = request.args.get("search", "").strip()

    conn = get_db_connection()

    products = conn.execute("""
        SELECT products.*, suppliers.supplier_name
        FROM products
        LEFT JOIN suppliers ON products.supplier_id = suppliers.id
        WHERE products.name LIKE ?
           OR products.sku LIKE ?
           OR products.category LIKE ?
        ORDER BY products.id DESC
    """, (
        f"%{search}%",
        f"%{search}%",
        f"%{search}%"
    )).fetchall()

    categories = conn.execute(
        "SELECT name FROM categories ORDER BY name"
    ).fetchall()

    suppliers = conn.execute(
        "SELECT * FROM suppliers ORDER BY supplier_name"
    ).fetchall()

    conn.close()

    return render_template(
        "products.html",
        products=products,
        search=search,
        categories=categories,
        suppliers=suppliers
    )


# PRODUCT DETAILS
@app.route("/product-details/<int:product_id>")
def product_details(product_id):
    conn = get_db_connection()

    product = conn.execute(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()

    conn.close()

    if product is None:
        return "Product not found", 404

    return render_template(
        "product_details.html",
        product=product
    )


# EDIT PRODUCT
@app.route("/edit-product/<int:product_id>", methods=["GET", "POST"])
def edit_product(product_id):
    conn = get_db_connection()

    if request.method == "POST":
        name = request.form["name"]
        sku = request.form["sku"]
        category = request.form["category"]
        buying_price = request.form["buying_price"]
        selling_price = request.form["selling_price"]
        quantity = request.form["quantity"]
        reorder_level = request.form["reorder_level"]

        supplier_id = request.form.get("supplier_id") or None

        conn.execute("""
            UPDATE products
            SET name = ?,
                sku = ?,
                category = ?,
                buying_price = ?,
                selling_price = ?,
                quantity = ?,
                reorder_level = ?,
                supplier_id = ?
            WHERE id = ?
        """, (
            name,
            sku,
            category,
            buying_price,
            selling_price,
            quantity,
            reorder_level,
            supplier_id,
            product_id
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("products"))

    product = conn.execute(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()

    if product is None:
        conn.close()
        return "Product not found", 404

    categories = conn.execute(
        "SELECT name FROM categories ORDER BY name"
    ).fetchall()

    suppliers = conn.execute(
        "SELECT id, supplier_name FROM suppliers ORDER BY supplier_name"
    ).fetchall()

    conn.close()

    return render_template(
        "edit_product.html",
        product=product,
        categories=categories,
        suppliers=suppliers
    )

# DELETE PRODUCT
@app.route("/delete-product/<int:product_id>", methods=["POST"])
def delete_product(product_id):
    conn = get_db_connection()

    conn.execute(
        "DELETE FROM products WHERE id = ?",
        (product_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("products"))


# ADD PRODUCT

@app.route("/add-product", methods=["POST"])
def add_product():
    name = request.form["name"].strip()
    sku = request.form["sku"].strip()
    category = request.form["category"]
    buying_price = request.form["buying_price"]
    selling_price = request.form["selling_price"]
    quantity = request.form["quantity"]
    reorder_level = request.form["reorder_level"]
    supplier_id = request.form.get("supplier_id") or None

    conn = get_db_connection()

    # Check whether SKU already exists
    existing_product = conn.execute(
        "SELECT id FROM products WHERE sku = ?",
        (sku,)
    ).fetchone()

    if existing_product:
        conn.close()
        flash(
            "This SKU already exists. Please enter a different SKU.",
            "error"
        )
        return redirect(url_for("products"))

    try:
        conn.execute("""
            INSERT INTO products
            (name, sku, category, buying_price, selling_price,
             quantity, reorder_level, supplier_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name, sku, category, buying_price,
            selling_price, quantity, reorder_level, supplier_id
        ))

        conn.commit()

    except (sqlite3.IntegrityError, psycopg.IntegrityError):
        conn.rollback()
        flash(
            "Unable to add product. This SKU may already exist.",
            "error"
        )
        conn.close()
        return redirect(url_for("products"))

    conn.close()

    flash("Product added successfully!", "success")
    return redirect(url_for("products"))

# STOCK MANAGEMENT
@app.route("/stock", methods=["GET", "POST"])
def stock_management():
    conn = get_db_connection()

    if request.method == "POST":
        product_id = request.form.get("product_id")
        movement_type = request.form.get("movement_type")
        notes = request.form.get("notes", "").strip()

        try:
            quantity = int(request.form.get("quantity", 0))
            product_id = int(product_id)
        except (ValueError, TypeError):
            conn.close()
            flash("Please enter valid product and quantity details.", "error")
            return redirect(url_for("stock_management"))

        product = conn.execute(
            "SELECT * FROM products WHERE id = ?",
            (product_id,)
        ).fetchone()

        if product is None or quantity <= 0 or movement_type not in ("IN", "OUT"):
            conn.close()
            flash("Invalid stock movement details.", "error")
            return redirect(url_for("stock_management"))

        current_quantity = product["quantity"]

        if movement_type == "OUT" and quantity > current_quantity:
            conn.close()
            flash("Insufficient stock available.", "error")
            return redirect(url_for("stock_management"))

        if movement_type == "IN":
            new_quantity = current_quantity + quantity
        else:
            new_quantity = current_quantity - quantity

        conn.execute(
            "UPDATE products SET quantity = ? WHERE id = ?",
            (new_quantity, product_id)
        )

        conn.execute("""
            INSERT INTO stock_movements
            (product_id, movement_type, quantity, notes)
            VALUES (?, ?, ?, ?)
        """, (product_id, movement_type, quantity, notes))

        conn.commit()
        conn.close()

        flash("Stock movement recorded successfully!", "success")
        return redirect(url_for("stock_management"))

    products = conn.execute(
        "SELECT id, name, sku FROM products ORDER BY name"
    ).fetchall()

    selected_product_id = request.args.get("product_id", type=int)

    conn.close()

    return render_template(
        "stock.html",
        products=products,
        selected_product_id=selected_product_id
    )


# STOCK HISTORY
@app.route("/stock-history")
def stock_history():
    conn = get_db_connection()

    movements = conn.execute("""
        SELECT
            stock_movements.id,
            products.name,
            products.sku,
            stock_movements.movement_type,
            stock_movements.quantity,
            stock_movements.notes,
            stock_movements.created_at
        FROM stock_movements
        JOIN products
        ON stock_movements.product_id = products.id
        ORDER BY stock_movements.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "stock_history.html",
        movements=movements
    )


# REPORTS
@app.route("/reports")
def reports():
    conn = get_db_connection()

    business = conn.execute(
        "SELECT business_name, currency FROM settings WHERE id = 1"
    ).fetchone()

    total_products = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    total_stock = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM products"
    ).fetchone()[0]

    low_stock = conn.execute("""
        SELECT COUNT(*) FROM products
        WHERE quantity > 0 AND quantity <= reorder_level
    """).fetchone()[0]

    out_of_stock = conn.execute("""
        SELECT COUNT(*) FROM products
        WHERE quantity = 0
    """).fetchone()[0]

    inventory_value = conn.execute(
        "SELECT COALESCE(SUM(quantity * buying_price), 0) FROM products"
    ).fetchone()[0]

    total_movements = conn.execute(
        "SELECT COUNT(*) FROM stock_movements"
    ).fetchone()[0]

    stock_in_units = conn.execute("""
        SELECT COALESCE(SUM(quantity), 0)
        FROM stock_movements
        WHERE LOWER(movement_type) LIKE '%in%'
    """).fetchone()[0]

    stock_out_units = conn.execute("""
        SELECT COALESCE(SUM(quantity), 0)
        FROM stock_movements
        WHERE LOWER(movement_type) LIKE '%out%'
    """).fetchone()[0]

    low_stock_products = conn.execute("""
        SELECT name, sku, quantity, reorder_level
        FROM products
        WHERE quantity > 0 AND quantity <= reorder_level
        ORDER BY quantity ASC
    """).fetchall()

    top_restocked_products = conn.execute("""
        SELECT
            products.name,
            products.sku,
            SUM(stock_movements.quantity) AS total_restocked
        FROM stock_movements
        JOIN products
        ON products.id = stock_movements.product_id
        WHERE LOWER(stock_movements.movement_type) LIKE '%in%'
        GROUP BY products.id, products.name, products.sku
        ORDER BY total_restocked DESC
        LIMIT 5
    """).fetchall()

    conn.close()

    return render_template(
        "reports.html",
        total_products=total_products,
        total_stock=total_stock,
        low_stock=low_stock,
        out_of_stock=out_of_stock,
        inventory_value=inventory_value,
        total_movements=total_movements,
        stock_in_units=stock_in_units,
        stock_out_units=stock_out_units,
        low_stock_products=low_stock_products,
        top_restocked_products=top_restocked_products,
        business=business
    )
# DOWNLOAD PDF REPORT
@app.route("/download-report")
def download_report():
    conn = get_db_connection()

    business = conn.execute(
        "SELECT business_name, currency FROM settings WHERE id = 1"
    ).fetchone()

    total_products = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    total_stock = conn.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM products"
    ).fetchone()[0]

    low_stock = conn.execute("""
        SELECT COUNT(*) FROM products
        WHERE quantity > 0 AND quantity <= reorder_level
    """).fetchone()[0]

    out_of_stock = conn.execute("""
        SELECT COUNT(*) FROM products
        WHERE quantity = 0
    """).fetchone()[0]

    inventory_value = conn.execute("""
        SELECT COALESCE(SUM(quantity * buying_price), 0)
        FROM products
    """).fetchone()[0]

    low_stock_products = conn.execute("""
        SELECT name, sku, quantity, reorder_level
        FROM products
        WHERE quantity > 0 AND quantity <= reorder_level
        ORDER BY quantity ASC
    """).fetchall()

    conn.close()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    content = []

    content.append(Paragraph(
        business["business_name"],
        styles["Title"]
    ))

    content.append(Paragraph(
        "Inventory Management Report",
        styles["Heading2"]
    ))

    content.append(Spacer(1, 20))

    summary_data = [
        ["Inventory Metric", "Value"],
        ["Total Products", str(total_products)],
        ["Total Stock Units", str(total_stock)],
        ["Low Stock Products", str(low_stock)],
        ["Out of Stock Products", str(out_of_stock)],
        [
            "Inventory Value",
            f"{business['currency']} {inventory_value:,.2f}"
        ]
    ]

    summary_table = Table(
        summary_data,
        colWidths=[250, 200]
    )

    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F1F5F9")),
    ]))

    content.append(summary_table)
    content.append(Spacer(1, 25))

    content.append(Paragraph(
        "Low Stock Products",
        styles["Heading2"]
    ))

    low_stock_data = [
        ["Product", "SKU", "Quantity", "Reorder Level"]
    ]

    for product in low_stock_products:
        low_stock_data.append([
            product["name"],
            product["sku"],
            str(product["quantity"]),
            str(product["reorder_level"])
        ])

    if not low_stock_products:
        low_stock_data.append([
            "No low-stock products",
            "-",
            "-",
            "-"
        ])

    low_stock_table = Table(
        low_stock_data,
        colWidths=[160, 100, 90, 100]
    )

    low_stock_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F1F5F9")),
    ]))

    content.append(low_stock_table)

    document.build(content)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="Inventory_Report.pdf",
        mimetype="application/pdf"
    )


# DOWNLOAD EXCEL REPORT
@app.route("/download-excel")
def download_excel():
    conn = get_db_connection()

    business = conn.execute(
        "SELECT business_name, currency FROM settings WHERE id = 1"
    ).fetchone()

    products = conn.execute("""
        SELECT name, sku, category, buying_price,
            selling_price, quantity, reorder_level
        FROM products
        ORDER BY name ASC
    """).fetchall()

    conn.close()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inventory Report"

    # Business heading
    sheet.merge_cells("A1:G1")
    sheet["A1"] = business["business_name"]
    sheet["A1"].font = Font(
        size=18,
        bold=True,
        color="FFFFFF"
    )

    sheet["A1"].fill = PatternFill(
        "solid",
        fgColor="17365D"
    )

    sheet["A1"].alignment = Alignment(horizontal="center")

    sheet.merge_cells("A2:G2")
    sheet["A2"] = "Inventory Management Report"
    sheet["A2"].font = Font(size=13, italic=True)
    sheet["A2"].alignment = Alignment(horizontal="center")

    # Column headings
    headers = [
        "Product Name",
        "SKU",
        "Category",
        "Buying Price",
        "Selling Price",
        "Quantity",
        "Reorder Level"
    ]

    for column, heading in enumerate(headers, start=1):
        cell = sheet.cell(row=4, column=column)
        cell.value = heading
        cell.font = Font(bold=True, color="FFFFFF")

        cell.fill = PatternFill(
            "solid",
            fgColor="2563EB"
        )

        cell.alignment = Alignment(horizontal="center")

    # Product records
    for row_number, product in enumerate(products, start=5):
        sheet.cell(row=row_number, column=1, value=product["name"])
        sheet.cell(row=row_number, column=2, value=product["sku"])
        sheet.cell(row=row_number, column=3, value=product["category"])
        sheet.cell(row=row_number, column=4, value=product["buying_price"])
        sheet.cell(row=row_number, column=5, value=product["selling_price"])
        sheet.cell(row=row_number, column=6, value=product["quantity"])
        sheet.cell(row=row_number, column=7, value=product["reorder_level"])

    # Currency information
    sheet["A3"] = f"Currency: {business['currency']}"

    # Column widths
    column_widths = [25, 18, 20, 18, 18, 15, 18]

    for index, width in enumerate(column_widths, start=1):
        sheet.column_dimensions[
            get_column_letter(index)
        ].width = width

    # Freeze headings and enable filters
    sheet.freeze_panes = "A5"
    sheet.auto_filter.ref = f"A4:G{max(sheet.max_row, 4)}"

    # Save workbook in memory
    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="Inventory_Report.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# PRODUCT LABEL
@app.route("/product-label/<int:product_id>")
def product_label(product_id):
    conn = get_db_connection()

    product = conn.execute("""
        SELECT id, name, sku, category
        FROM products
        WHERE id = ?
    """, (product_id,)).fetchone()

    conn.close()

    if product is None:
        return "Product not found", 404

    return render_template(
        "product_label.html",
        product=product
    )


# PRODUCT BARCODE
@app.route("/product-barcode/<int:product_id>")
def product_barcode(product_id):
    conn = get_db_connection()

    product = conn.execute("""
        SELECT id, name, sku
        FROM products
        WHERE id = ?
    """, (product_id,)).fetchone()

    conn.close()

    if product is None:
        return "Product not found", 404

    barcode_class = barcode.get_barcode_class("code128")

    barcode_image = barcode_class(
        str(product["sku"]),
        writer=ImageWriter()
    )

    buffer = BytesIO()

    barcode_image.write(buffer)
    buffer.seek(0)

    return send_file(
        buffer,
        mimetype="image/png",
        as_attachment=False,
        download_name=f"product_{product_id}_barcode.png"
    )


# PRODUCT QR CODE
@app.route("/product-qr/<int:product_id>")
def product_qr(product_id):
    conn = get_db_connection()

    product = conn.execute("""
        SELECT id, name, sku, category, quantity
        FROM products
        WHERE id = ?
    """, (product_id,)).fetchone()

    conn.close()

    if product is None:
        return "Product not found", 404

    qr_data = (
        f"Product: {product['name']}\n"
        f"SKU: {product['sku']}\n"
        f"Category: {product['category'] or 'Uncategorised'}\n"
        f"Quantity: {product['quantity']}"
    )

    qr_image = qrcode.make(qr_data)

    buffer = BytesIO()
    qr_image.save(buffer, format="PNG")
    buffer.seek(0)

    return send_file(
        buffer,
        mimetype="image/png",
        as_attachment=True,
        download_name=f"product_{product_id}_QR.png"
    )
# CATEGORIES
@app.route("/categories")
def categories():
    conn = get_db_connection()

    categories = conn.execute("""
        SELECT
            categories.name,
            COUNT(products.id) AS product_count
        FROM categories
        LEFT JOIN products
        ON products.category = categories.name
        GROUP BY categories.id, categories.name
        ORDER BY categories.name
    """).fetchall()

    conn.close()

    return render_template(
        "categories.html",
        categories=categories
    )


# ADD CATEGORY
@app.route("/add-category", methods=["POST"])
def add_category():
    category_name = request.form.get("category_name", "").strip()

    if not category_name:
        flash("Category name is required.", "error")
        return redirect(url_for("categories"))

    conn = get_db_connection()

    try:
        conn.execute(
            "INSERT INTO categories (name) VALUES (?)",
            (category_name,)
        )
        conn.commit()

    except (sqlite3.IntegrityError, psycopg.IntegrityError):
        conn.close()
        flash("This category already exists.", "error")
        return redirect(url_for("categories"))

    conn.close()

    flash("Category added successfully!", "success")
    return redirect(url_for("categories"))


# DELETE CATEGORY
@app.route("/delete-category/<string:category_name>", methods=["POST"])
def delete_category(category_name):
    conn = get_db_connection()

    product_count = conn.execute(
        "SELECT COUNT(*) FROM products WHERE category = ?",
        (category_name,)
    ).fetchone()[0]

    if product_count > 0:
        conn.close()
        flash("Cannot delete a category that contains products.", "error")
        return redirect(url_for("categories"))

    conn.execute(
        "DELETE FROM categories WHERE name = ?",
        (category_name,)
    )

    conn.commit()
    conn.close()

    flash("Category deleted successfully!", "success")
    return redirect(url_for("categories"))


# SUPPLIERS MANAGEMENT
@app.route("/suppliers")
def suppliers():
    conn = get_db_connection()

    suppliers = conn.execute("""
        SELECT *
        FROM suppliers
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "suppliers.html",
        suppliers=suppliers
    )


# ADD SUPPLIER
@app.route("/add-supplier", methods=["POST"])
def add_supplier():
    supplier_name = request.form.get("supplier_name", "").strip()
    contact_person = request.form.get("contact_person", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()
    address = request.form.get("address", "").strip()

    if not supplier_name:
        flash("Supplier name is required.", "error")
        return redirect(url_for("suppliers"))

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO suppliers (
            supplier_name,
            contact_person,
            phone,
            email,
            address
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        supplier_name,
        contact_person,
        phone,
        email,
        address
    ))

    conn.commit()
    conn.close()

    flash("Supplier added successfully!", "success")

    return redirect(url_for("suppliers"))


# EDIT SUPPLIER
@app.route("/edit-supplier/<int:supplier_id>", methods=["GET", "POST"])
def edit_supplier(supplier_id):
    conn = get_db_connection()

    supplier = conn.execute(
        "SELECT * FROM suppliers WHERE id = ?",
        (supplier_id,)
    ).fetchone()

    if supplier is None:
        conn.close()
        return "Supplier not found", 404

    if request.method == "POST":
        supplier_name = request.form.get("supplier_name", "").strip()
        contact_person = request.form.get("contact_person", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()

        if not supplier_name:
            conn.close()
            flash("Supplier name is required.", "error")
            return redirect(
                url_for("edit_supplier", supplier_id=supplier_id)
            )

        conn.execute("""
            UPDATE suppliers
            SET supplier_name = ?,
                contact_person = ?,
                phone = ?,
                email = ?,
                address = ?
            WHERE id = ?
        """, (
            supplier_name,
            contact_person,
            phone,
            email,
            address,
            supplier_id
        ))

        conn.commit()
        conn.close()

        flash("Supplier updated successfully!", "success")
        return redirect(url_for("suppliers"))

    conn.close()

    return render_template(
        "edit_supplier.html",
        supplier=supplier
    )


# DELETE SUPPLIER
@app.route("/delete-supplier/<int:supplier_id>", methods=["POST"])
def delete_supplier(supplier_id):
    conn = get_db_connection()

    supplier = conn.execute(
        "SELECT id FROM suppliers WHERE id = ?",
        (supplier_id,)
    ).fetchone()

    if supplier is None:
        conn.close()
        flash("Supplier not found.", "error")
        return redirect(url_for("suppliers"))

    conn.execute(
        "DELETE FROM suppliers WHERE id = ?",
        (supplier_id,)
    )

    conn.commit()
    conn.close()

    flash("Supplier deleted successfully!", "success")

    return redirect(url_for("suppliers"))


# BUSINESS SETTINGS
@app.route("/settings", methods=["GET", "POST"])
def business_settings():
    conn = get_db_connection()

    if request.method == "POST":
        business_name = request.form.get("business_name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        currency = request.form.get("currency", "KSh")

        if not business_name:
            conn.close()
            flash("Business name is required.", "error")
            return redirect(url_for("business_settings"))

        conn.execute("""
            UPDATE settings
            SET business_name = ?, phone = ?, email = ?,
                address = ?, currency = ?
            WHERE id = 1
        """, (business_name, phone, email, address, currency))

        conn.commit()
        conn.close()

        flash("Business settings saved successfully!", "success")
        return redirect(url_for("business_settings"))

    settings = conn.execute(
        "SELECT * FROM settings WHERE id = 1"
    ).fetchone()

    conn.close()

    return render_template(
        "settings.html",
        settings=settings
    )


# RUN APPLICATION
initialize_db()

if __name__ == "__main__":
    app.run(debug=not bool(os.environ.get("VERCEL")))