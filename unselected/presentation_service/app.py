"""
Presentation Service - Flask-based web interface for the Warehouse Inventory System.

This service is responsible purely for the presentation layer. It renders HTML pages,
handles form submissions, and forwards requests to the downstream microservices
that will be implemented separately (Logic Service, Data Service, etc.).
"""

import os
from collections import defaultdict
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash
import requests

# Service configuration
# Presentation service should call the Orchestrating Service, not individual microservices
ORCHESTRATING_SERVICE_URL = os.getenv("ORCHESTRATING_SERVICE_URL", "http://localhost:8002")
PRESENTATION_PORT = int(os.getenv("PRESENTATION_PORT", "8000"))

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")


class ServiceClient:
    """Client for making HTTP requests to backend microservices."""
    
    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
    
    def _request(self, method: str, path: str, **kwargs):
        """Make HTTP request to service."""
        url = f"{self.base_url}{path}"
        try:
            response = requests.request(
                method=method,
                url=url,
                timeout=self.timeout,
                **kwargs
            )
            response.raise_for_status()
            return response.json() if response.content else {}
        except requests.exceptions.RequestException as e:
            app.logger.error(f"Service request failed: {method} {url} - {e}")
            raise

# Client for the Orchestrating Service (which routes to individual microservices)
orchestrating_client = ServiceClient(ORCHESTRATING_SERVICE_URL)


# ============================================================================
# Routes - Dashboard
# ============================================================================

@app.route("/")
def dashboard():
    """Main dashboard page."""
    try:
        # Get inventory data to calculate accurate metrics
        inventory_items = orchestrating_client._request("GET", "/inventory")
        
        # Calculate total products (unique SKUs)
        total_products = len(set(item.get("sku", "") for item in inventory_items if item.get("sku")))
        
        # Calculate total inventory value (sum of amt * unit_price)
        total_inventory_value = sum(
            item.get("amt", 0) * item.get("unit_price", 0.0) 
            for item in inventory_items
        )
        
        # Get stock alerts
        alerts = orchestrating_client._request("GET", "/inventory/alerts")
        stock_alerts_count = len(alerts) if alerts else 0
        
        # Get recent notifications
        notifications = orchestrating_client._request("GET", "/notifications")
        
        # Build metrics dictionary with calculated values
        metrics = {
            "total_products": total_products,
            "total_inventory_value": total_inventory_value,
            "inventory_value": total_inventory_value,  # Alias for compatibility
        }
        
        return render_template(
            "dashboard.html",
            metrics=metrics,
            alerts=alerts,
            notifications=notifications,
            stock_alerts_count=stock_alerts_count
        )
    except Exception as e:
        flash(f"Error loading dashboard: {str(e)}", "error")
        return render_template(
            "dashboard.html",
            metrics={"total_products": 0, "total_inventory_value": 0.0, "inventory_value": 0.0},
            alerts=[],
            notifications=[],
            stock_alerts_count=0
        )


# ============================================================================
# Routes - Products
# ============================================================================

@app.route("/products")
def products():
    """List all products from inventory."""
    try:
        # Get products from inventory service
        inventory_items = orchestrating_client._request("GET", "/inventory")
        # Extract product information from inventory items
        products = []
        for item in inventory_items:
            products.append({
                "sku": item.get("sku", ""),
                "name": item.get("product_name", ""),
                "category": item.get("category", ""),
                "unit_price": item.get("unit_price", 0.0)
            })
        return render_template("products.html", products=products)
    except Exception as e:
        flash(f"Error loading products: {str(e)}", "error")
        return render_template("products.html", products=[])


@app.route("/products/new", methods=["GET", "POST"])
def create_product():
    """Create a new product."""
    if request.method == "POST":
        try:
            product_data = {
                "sku": request.form.get("sku"),
                "name": request.form.get("name"),
                "description": request.form.get("description", ""),
                "category": request.form.get("category", ""),
                "unit_price": float(request.form.get("unit_price", 0)),
                "vendor": request.form.get("vendor", ""),
                "is_active": request.form.get("is_active", "true") == "true"
            }
            
            # Send to orchestrating service
            result = orchestrating_client._request("POST", "/products", json=product_data)
            flash("Product created successfully!", "success")
            return redirect(url_for("products"))
        except Exception as e:
            flash(f"Error creating product: {str(e)}", "error")
    
    return render_template("product_form.html", product=None)


@app.route("/products/<sku>/edit", methods=["GET", "POST"])
def edit_product(sku):
    """Edit an existing product."""
    if request.method == "POST":
        try:
            product_data = {
                "sku": sku,
                "name": request.form.get("name"),
                "description": request.form.get("description", ""),
                "category": request.form.get("category", ""),
                "unit_price": float(request.form.get("unit_price", 0)),
                "vendor": request.form.get("vendor", ""),
                "is_active": request.form.get("is_active", "true") == "true"
            }
            
            result = orchestrating_client._request("PUT", f"/products/{sku}", json=product_data)
            flash("Product updated successfully!", "success")
            return redirect(url_for("products"))
        except Exception as e:
            flash(f"Error updating product: {str(e)}", "error")
    
    try:
        products = orchestrating_client._request("GET", "/products")
        product = next((p for p in products if p["sku"] == sku), None)
        if not product:
            flash("Product not found", "error")
            return redirect(url_for("products"))
        return render_template("product_form.html", product=product)
    except Exception as e:
        flash(f"Error loading product: {str(e)}", "error")
        return redirect(url_for("products"))


@app.route("/products/<sku>/archive", methods=["POST"])
def archive_product(sku):
    """Archive a product."""
    try:
        orchestrating_client._request("DELETE", f"/products/{sku}")
        flash("Product archived successfully!", "success")
    except Exception as e:
        flash(f"Error archiving product: {str(e)}", "error")
    return redirect(url_for("products"))


# ============================================================================
# Routes - Inventory
# ============================================================================

@app.route("/inventory")
def inventory():
    """View inventory levels."""
    try:
        inventory_items = orchestrating_client._request("GET", "/inventory")
        return render_template("inventory.html", inventory=inventory_items)
    except Exception as e:
        flash(f"Error loading inventory: {str(e)}", "error")
        return render_template("inventory.html", inventory=[])


@app.route("/inventory/adjust", methods=["POST"])
def adjust_inventory():
    """Adjust inventory levels."""
    try:
        adjustment_data = {
            "sku": request.form.get("sku"),
            "delta": int(request.form.get("delta", 0)),
            "reason": request.form.get("reason", ""),
            "performed_by": request.form.get("performed_by", "system"),
            "performed_at": datetime.now().isoformat()
        }
        
        result = orchestrating_client._request("POST", "/inventory/adjust", json=adjustment_data)
        flash("Inventory adjusted successfully!", "success")
    except Exception as e:
        flash(f"Error adjusting inventory: {str(e)}", "error")
    return redirect(url_for("inventory"))


@app.route("/inventory/new", methods=["GET", "POST"])
def create_inventory_item():
    """Create a new inventory item."""
    if request.method == "POST":
        try:
            # Get username from form
            username = request.form.get("username", "").strip()
            
            # Collect form data to preserve it on error
            form_data = {
                "username": request.form.get("username", ""),
                "sku": request.form.get("sku", ""),
                "product_name": request.form.get("product_name", ""),
                "product_desc": request.form.get("product_desc", ""),
                "category": request.form.get("category", ""),
                "unit_price": request.form.get("unit_price", "0"),
                "vendor": request.form.get("vendor", ""),
                "loc": request.form.get("loc", ""),
                "amt": request.form.get("amt", "0"),
            }
            
            # Validate username exists in authentication database
            if not username:
                flash("Username is required", "error")
                return render_template("inventory_form.html", form_data=form_data)
            
            try:
                # Check if username exists via orchestrating service
                username_url = f"{ORCHESTRATING_SERVICE_URL}/auth/users/username/{username}"
                response = requests.get(username_url, timeout=5)
                
                if response.status_code == 404:
                    flash("User doesn't exist", "error")
                    return render_template("inventory_form.html", form_data=form_data)
                elif response.status_code != 200:
                    flash(f"Error validating username: HTTP {response.status_code}", "error")
                    return render_template("inventory_form.html", form_data=form_data)
                
                # If we get here, username exists and is valid
            except requests.exceptions.RequestException as auth_error:
                # Network or connection error
                flash(f"Error connecting to authentication service: {str(auth_error)}", "error")
                return render_template("inventory_form.html", form_data=form_data)
            except Exception as auth_error:
                # Other errors
                flash(f"Error validating username: {str(auth_error)}", "error")
                return render_template("inventory_form.html", form_data=form_data)
            
            # Username is valid, proceed with inventory item creation
            item_data = {
                "sku": request.form.get("sku", ""),
                "product_name": request.form.get("product_name", ""),
                "product_desc": request.form.get("product_desc", ""),
                "category": request.form.get("category", ""),
                "unit_price": float(request.form.get("unit_price", 0)),
                "vendor": request.form.get("vendor", ""),
                "loc": request.form.get("loc", ""),
                "amt": int(request.form.get("amt", 0)),
                "is_active": True
            }
            
            result = orchestrating_client._request("POST", "/inventory", json=item_data)
            flash("Inventory item created successfully!", "success")
            return redirect(url_for("inventory"))
        except Exception as e:
            flash(f"Error creating inventory item: {str(e)}", "error")
            # Preserve form data on error
            form_data = {
                "username": request.form.get("username", ""),
                "sku": request.form.get("sku", ""),
                "product_name": request.form.get("product_name", ""),
                "product_desc": request.form.get("product_desc", ""),
                "category": request.form.get("category", ""),
                "unit_price": request.form.get("unit_price", "0"),
                "vendor": request.form.get("vendor", ""),
                "loc": request.form.get("loc", ""),
                "amt": request.form.get("amt", "0"),
            }
            return render_template("inventory_form.html", form_data=form_data)
    
    return render_template("inventory_form.html", form_data=None)


@app.route("/inventory/<int:item_id>/delete", methods=["POST"])
def delete_inventory_item(item_id):
    """Delete an inventory item."""
    try:
        orchestrating_client._request("DELETE", f"/inventory/{item_id}")
        flash("Inventory item deleted successfully!", "success")
    except Exception as e:
        flash(f"Error deleting inventory item: {str(e)}", "error")
    return redirect(url_for("inventory"))




# ============================================================================
# Routes - Reports
# ============================================================================

@app.route("/reports")
def reports():
    """View reports and analytics."""
    try:
        # Get inventory data to calculate reports
        inventory_items = orchestrating_client._request("GET", "/inventory")
        
        # Calculate summary metrics
        total_skus = len(set(item.get("sku", "") for item in inventory_items if item.get("sku")))
        total_inventory_value = sum(
            item.get("amt", 0) * item.get("unit_price", 0.0) 
            for item in inventory_items
        )
        
        # Calculate category breakdown
        category_totals = defaultdict(lambda: {"products": set(), "units": 0, "value": 0.0})
        
        for item in inventory_items:
            category = item.get("category") or "Uncategorized"
            sku = item.get("sku", "")
            amt = item.get("amt", 0)
            unit_price = item.get("unit_price", 0.0)
            
            category_totals[category]["products"].add(sku)
            category_totals[category]["units"] += amt
            category_totals[category]["value"] += amt * unit_price
        
        # Convert to list of tuples for template
        category_data = [
            {
                "category": category,
                "products": len(data["products"]),
                "units": int(data["units"]),
                "value": data["value"]
            }
            for category, data in sorted(category_totals.items())
        ]
        
        summary_text = f"Tracking {total_skus} SKUs in system, Inventory book value ${total_inventory_value:,.2f}."
        
        return render_template(
            "reports.html",
            summary_text=summary_text,
            category_data=category_data
        )
    except Exception as e:
        flash(f"Error loading reports: {str(e)}", "error")
        return render_template(
            "reports.html",
            summary_text="Error loading report data.",
            category_data=[]
        )


# ============================================================================
# Routes - Users
# ============================================================================

@app.route("/users")
def users():
    """List all users from Auth Service."""
    try:
        users = orchestrating_client._request("GET", "/auth/users")
        return render_template("users.html", users=users)
    except Exception as e:
        flash(f"Error loading users: {str(e)}", "error")
        return render_template("users.html", users=[])


@app.route("/users/new", methods=["GET", "POST"])
def create_user():
    """Create a new user via Auth Service."""
    if request.method == "POST":
        try:
            user_data = {
                "user_id": request.form.get("user_id", ""),
                "username": request.form.get("username", ""),
                "name": request.form.get("name", ""),
                "email": request.form.get("email", ""),
                "role": request.form.get("role", "warehouse_employee"),
                "permissions": [],
                "is_active": request.form.get("is_active", "true") == "true"
            }
            
            result = orchestrating_client._request("POST", "/auth/users", json=user_data)
            flash("User created successfully!", "success")
            return redirect(url_for("users"))
        except Exception as e:
            flash(f"Error creating user: {str(e)}", "error")
    
    # Get available roles
    try:
        roles_response = orchestrating_client._request("GET", "/auth/roles")
        roles = roles_response.get("roles", [])
    except Exception as e:
        roles = ["warehouse_employee", "manager", "admin", "accountant"]
    
    return render_template("user_form.html", user=None, roles=roles)


@app.route("/users/<user_id>/delete", methods=["POST"])
def delete_user(user_id):
    """Delete a user via Auth Service."""
    try:
        orchestrating_client._request("DELETE", f"/auth/users/{user_id}")
        flash("User deleted successfully!", "success")
    except Exception as e:
        flash(f"Error deleting user: {str(e)}", "error")
    return redirect(url_for("users"))


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PRESENTATION_PORT, debug=True)

