from flask import Blueprint, render_template, request, redirect, session, url_for
from werkzeug.security import check_password_hash
from app import mysql
from functools import wraps

bp = Blueprint('admin', __name__, url_prefix='/admin')

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM admins WHERE username = %s", (username,))
        admin = cur.fetchone()
        cur.close()
        
        if admin and check_password_hash(admin['password'], password):
            session['admin_id'] = admin['id']
            session['admin_username'] = admin['username']
            return redirect(url_for('admin.dashboard'))
        return render_template('admin/login.html', error='Identifiants invalides')
    
    return render_template('admin/login.html')

@bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('admin.login'))

@bp.route('/dashboard')
@login_required
def dashboard():
    cur = mysql.connection.cursor()
    
    cur.execute("SELECT COUNT(*) as total FROM orders WHERE status != 'cancelled'")
    total_orders = cur.fetchone()['total']
    
    cur.execute("SELECT SUM(total_price) as revenue FROM orders WHERE payment_status = 'completed'")
    result = cur.fetchone()
    revenue = result['revenue'] if result['revenue'] else 0
    
    cur.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'pending'")
    pending = cur.fetchone()['count']
    
    cur.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 10")
    recent_orders = cur.fetchall()
    cur.close()
    
    return render_template('admin/dashboard.html', 
                         total_orders=total_orders,
                         revenue=revenue,
                         pending=pending,
                         recent_orders=recent_orders)

@bp.route('/dishes')
@login_required
def dishes():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM dishes ORDER BY category, name")
    dishes = cur.fetchall()
    cur.close()
    return render_template('admin/dishes.html', dishes=dishes)

@bp.route('/orders')
@login_required
def orders():
    status_filter = request.args.get('status', 'all')
    cur = mysql.connection.cursor()
    
    if status_filter == 'all':
        cur.execute("SELECT * FROM orders ORDER BY created_at DESC")
    else:
        cur.execute("SELECT * FROM orders WHERE status = %s ORDER BY created_at DESC", (status_filter,))
    
    orders_list = cur.fetchall()
    cur.close()
    return render_template('admin/orders.html', orders=orders_list, status_filter=status_filter)