from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_required, current_user
from flask_wtf.csrf import CSRFProtect
import os
import logging
from datetime import datetime

# Import your modules
from models import db, User, Product, Order
from forms import ProductForm, OrderForm, SearchFilterForm
from auth import auth_bp
# ─── App Initialization ────────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'inventory-secret-key-2024')
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{os.path.join(BASE_DIR, "instance", "inventory.db")}')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ─── Initialize Extensions ─────────────────────────────────────────────
db.init_app(app)
csrf = CSRFProtect(app)

# ─── Login Manager ─────────────────────────────────────────────────────
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please login to access this page.'
login_manager.login_message_category = 'warning'

@login_manager.user_loader
def load_user(user_id):
    try:
        return User.query.get(int(user_id))
    except:
        return None

# ─── Register Blueprints ──────────────────────────────────────────────
app.register_blueprint(auth_bp)

# ─── Error Handlers ────────────────────────────────────────────────────
@app.errorhandler(404)
def not_found(error):
    return render_template('error.html', error_code=404, message='Page not found'), 404

@app.errorhandler(500)
def internal_error(error):
    app.logger.error(f'Server Error: {error}')
    return render_template('error.html', error_code=500, message='Internal server error'), 500

@app.errorhandler(403)
def forbidden(error):
    return render_template('error.html', error_code=403, message='Access denied'), 403

@app.errorhandler(Exception)
def handle_exception(e):
    app.logger.error(f'Unhandled Exception: {str(e)}')
    return render_template('error.html', error_code=500, message='Something went wrong'), 500

# ─── Routes ─────────────────────────────────────────────────────────────

@app.route('/')
@login_required
def dashboard():
    try:
        products = Product.query.all()
        total_products = len(products)
        total_value = sum(p.total_value for p in products)
        low_stock_items = [p for p in products if p.is_low_stock]
        recent_orders = Order.query.order_by(Order.created_at.desc()).limit(5).all()
        categories = list(set(p.category for p in products))

        return render_template('dashboard.html',
            products=products,
            total_products=total_products,
            total_value=total_value,
            low_stock_items=low_stock_items,
            recent_orders=recent_orders,
            categories=categories
        )
    except Exception as e:
        app.logger.error(f'Dashboard error: {str(e)}')
        flash('Error loading dashboard', 'danger')
        return render_template('dashboard.html', products=[], total_products=0, total_value=0, low_stock_items=[], recent_orders=[], categories=[])


@app.route('/products')
@login_required
def products():
    try:
        form = SearchFilterForm(request.args)
        query = Product.query
        
        if request.args.get('search'):
            query = query.filter(Product.name.ilike(f'%{request.args.get("search")}%'))
        if request.args.get('category'):
            query = query.filter_by(category=request.args.get('category'))
        
        products = query.all()
        categories = [r[0] for r in db.session.query(Product.category).distinct()]
        
        return render_template('products.html', 
            products=products, 
            categories=categories,
            search=request.args.get('search', ''),
            selected_category=request.args.get('category', ''),
            form=form
        )
    except Exception as e:
        app.logger.error(f'Products error: {str(e)}')
        flash('Error loading products', 'danger')
        return redirect(url_for('dashboard'))


@app.route('/products/add', methods=['GET', 'POST'])
@login_required
def add_product():
    form = ProductForm()
    
    if form.validate_on_submit():
        try:
            product = Product(
                name=form.name.data,
                category=form.category.data,
                quantity=form.quantity.data,
                unit_price=form.unit_price.data,
                low_stock_threshold=form.low_stock_threshold.data,
                supplier=form.supplier.data or ''
            )
            db.session.add(product)
            db.session.commit()
            flash(f'Product "{product.name}" added successfully!', 'success')
            return redirect(url_for('products'))
        except Exception as e:
            db.session.rollback()
            app.logger.error(f'Add product error: {str(e)}')
            flash('Error adding product. Please try again.', 'danger')
    
    return render_template('product_form.html', form=form, product=None)


@app.route('/products/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    try:
        product = Product.query.get_or_404(id)
        form = ProductForm(obj=product)
        
        if form.validate_on_submit():
            product.name = form.name.data
            product.category = form.category.data
            product.quantity = form.quantity.data
            product.unit_price = form.unit_price.data
            product.low_stock_threshold = form.low_stock_threshold.data
            product.supplier = form.supplier.data or ''
            db.session.commit()
            flash(f'Product "{product.name}" updated!', 'success')
            return redirect(url_for('products'))
        
        return render_template('product_form.html', form=form, product=product)
    except Exception as e:
        app.logger.error(f'Edit product error: {str(e)}')
        flash('Error editing product', 'danger')
        return redirect(url_for('products'))


@app.route('/products/delete/<int:id>', methods=['POST'])
@login_required
def delete_product(id):
    try:
        product = Product.query.get_or_404(id)
        name = product.name
        
        # Check if product has orders
        if product.orders:
            flash(f'Cannot delete "{name}" - it has existing orders.', 'danger')
            return redirect(url_for('products'))
        
        db.session.delete(product)
        db.session.commit()
        flash(f'Product "{name}" deleted.', 'warning')
    except Exception as e:
        db.session.rollback()
        app.logger.error(f'Delete product error: {str(e)}')
        flash('Error deleting product', 'danger')
    
    return redirect(url_for('products'))


@app.route('/orders', methods=['GET', 'POST'])
@login_required
def orders():
    form = OrderForm()
    
    # Populate product choices
    try:
        products = Product.query.all()
        form.product_id.choices = [(p.id, f'{p.name} ({p.quantity} in stock)') for p in products]
        if not products:
            flash('Please add products before creating orders.', 'warning')
    except Exception as e:
        app.logger.error(f'Orders load error: {str(e)}')
        flash('Error loading products', 'danger')
        return redirect(url_for('dashboard'))
    
    if form.validate_on_submit():
        try:
            product = Product.query.get_or_404(form.product_id.data)
            
            if form.order_type.data == 'OUT' and product.quantity < form.quantity.data:
                flash(f'Not enough stock! Only {product.quantity} units available.', 'danger')
                return render_template('orders.html', form=form, orders=Order.query.order_by(Order.created_at.desc()).all(), products=products)
            
            if form.order_type.data == 'IN':
                product.quantity += form.quantity.data
            else:
                product.quantity -= form.quantity.data
            
            order = Order(
                product_id=product.id,
                order_type=form.order_type.data,
                quantity=form.quantity.data,
                note=form.note.data or '',
                created_by=current_user.id
            )
            db.session.add(order)
            db.session.commit()
            flash(f'Order recorded: {form.order_type.data} {form.quantity.data} units of {product.name}', 'success')
            return redirect(url_for('orders'))
        except Exception as e:
            db.session.rollback()
            app.logger.error(f'Order error: {str(e)}')
            flash('Error recording order', 'danger')
    
    # GET request
    all_orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('orders.html', form=form, orders=all_orders, products=products)


@app.route('/alerts')
@login_required
def alerts():
    try:
        low_stock = Product.query.filter(Product.quantity <= Product.low_stock_threshold).all()
        out_of_stock = Product.query.filter(Product.quantity == 0).all()
        return render_template('alerts.html', low_stock=low_stock, out_of_stock=out_of_stock)
    except Exception as e:
        app.logger.error(f'Alerts error: {str(e)}')
        flash('Error loading alerts', 'danger')
        return render_template('alerts.html', low_stock=[], out_of_stock=[])


@app.route('/reports')
@login_required
def reports():
    try:
        products = Product.query.all()
        orders = Order.query.order_by(Order.created_at.desc()).all()
        total_value = sum(p.total_value for p in products)
        total_in = sum(o.quantity for o in orders if o.order_type == 'IN')
        total_out = sum(o.quantity for o in orders if o.order_type == 'OUT')
        
        by_category = {}
        for p in products:
            if p.category not in by_category:
                by_category[p.category] = {'count': 0, 'value': 0}
            by_category[p.category]['count'] += p.quantity
            by_category[p.category]['value'] += p.total_value
            
        return render_template('reports.html', 
            products=products, orders=orders,
            total_value=total_value, total_in=total_in,
            total_out=total_out, by_category=by_category
        )
    except Exception as e:
        app.logger.error(f'Reports error: {str(e)}')
        flash('Error loading reports', 'danger')
        return render_template('reports.html', products=[], orders=[], total_value=0, total_in=0, total_out=0, by_category={})


@app.route('/api/stats')
def api_stats():
    try:
        products = Product.query.all()
        return jsonify({
            'success': True,
            'data': {
                'total_products': len(products),
                'total_value': sum(p.total_value for p in products),
                'low_stock_count': sum(1 for p in products if p.is_low_stock),
                'out_of_stock_count': sum(1 for p in products if p.quantity == 0),
                'timestamp': datetime.utcnow().isoformat()
            }
        })
    except Exception as e:
        app.logger.error(f'API stats error: {str(e)}')
        return jsonify({'success': False, 'error': str(e)}), 500


# ─── Helper Routes ──────────────────────────────────────────────────────
@app.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat()
    })


# ─── Initialization ────────────────────────────────────────────────────
def seed_data():
    try:
        if Product.query.count() == 0:
            # Create demo user if none exists
            if not User.query.filter_by(username='demo').first():
                from werkzeug.security import generate_password_hash
                demo_user = User(
                    username='demo',
                    email='demo@example.com',
                    password_hash=generate_password_hash('demopass123'),
                    is_admin=True
                )
                db.session.add(demo_user)
                db.session.commit()
            
            samples = [
                Product(name='Laptop Dell XPS', category='Electronics', quantity=25,
                        unit_price=1200.00, low_stock_threshold=5, supplier='Dell Inc.'),
                Product(name='Office Chair', category='Furniture', quantity=8,
                        unit_price=250.00, low_stock_threshold=10, supplier='IKEA'),
                Product(name='A4 Paper Ream', category='Stationery', quantity=3,
                        unit_price=5.50, low_stock_threshold=20, supplier='Staples'),
                Product(name='Wireless Mouse', category='Electronics', quantity=40,
                        unit_price=35.00, low_stock_threshold=10, supplier='Logitech'),
                Product(name='USB-C Hub', category='Electronics', quantity=0,
                        unit_price=45.00, low_stock_threshold=5, supplier='Anker'),
            ]
            db.session.add_all(samples)
            db.session.commit()
    except Exception as e:
        app.logger.error(f'Seed data error: {str(e)}')


with app.app_context():
    db.create_all()
    seed_data()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)