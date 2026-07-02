from flask import Blueprint, render_template
from app import mysql

bp = Blueprint('client', __name__, url_prefix='/client')

@bp.route('/')
def index():
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM dishes WHERE available = TRUE ORDER BY category, name")
        dishes = cur.fetchall()
        cur.close()
        return render_template('client/menu.html', dishes=dishes)
    except Exception as e:
        return render_template('client/menu.html', dishes=[], error=str(e))

@bp.route('/confirmation/<int:order_id>')
def confirmation(order_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT o.*, 
                   GROUP_CONCAT(CONCAT(d.name, ' x', oi.quantity) SEPARATOR ', ') as items
            FROM orders o
            LEFT JOIN order_items oi ON o.id = oi.order_id
            LEFT JOIN dishes d ON oi.dish_id = d.id
            WHERE o.id = %s
            GROUP BY o.id
        """, (order_id,))
        order = cur.fetchone()
        cur.close()
        
        if not order:
            return render_template('client/confirmation.html', order=None, error="Commande non trouvée")
        return render_template('client/confirmation.html', order=order)
    except Exception as e:
        return render_template('client/confirmation.html', order=None, error=str(e))