from flask import Blueprint, request, jsonify
from app import mysql
from werkzeug.security import generate_password_hash

bp = Blueprint('api', __name__, url_prefix='/api')

# ==================== DISHES API ====================

@bp.route('/dishes', methods=['GET'])
def get_dishes():
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM dishes ORDER BY category, name")
        dishes = cur.fetchall()
        cur.close()
        return jsonify(dishes)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/dishes/<int:dish_id>', methods=['GET'])
def get_dish(dish_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM dishes WHERE id = %s", (dish_id,))
        dish = cur.fetchone()
        cur.close()
        
        if not dish:
            return jsonify({'error': 'Plat non trouvé'}), 404
        return jsonify(dish)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/dishes', methods=['POST'])
def create_dish():
    try:
        data = request.get_json()
        
        if not data.get('name') or not data.get('price'):
            return jsonify({'error': 'Nom et prix requis'}), 400
        
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO dishes (name, description, price, category, image_url)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            data.get('name'),
            data.get('description'),
            data.get('price'),
            data.get('category'),
            data.get('image_url')
        ))
        mysql.connection.commit()
        
        dish_id = cur.lastrowid
        cur.close()
        
        return jsonify({'id': dish_id, 'message': 'Plat créé'}), 201
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/dishes/<int:dish_id>', methods=['PUT'])
def update_dish(dish_id):
    try:
        data = request.get_json()
        
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM dishes WHERE id = %s", (dish_id,))
        dish = cur.fetchone()
        
        if not dish:
            cur.close()
            return jsonify({'error': 'Plat non trouvé'}), 404
        
        updates = []
        values = []
        
        for field in ['name', 'description', 'price', 'category', 'image_url', 'available']:
            if field in data:
                updates.append(f"{field} = %s")
                values.append(data[field])
        
        if not updates:
            cur.close()
            return jsonify({'error': 'Aucune donnée à mettre à jour'}), 400
        
        values.append(dish_id)
        
        query = f"UPDATE dishes SET {', '.join(updates)} WHERE id = %s"
        cur.execute(query, values)
        mysql.connection.commit()
        cur.close()
        
        return jsonify({'message': 'Plat mis à jour'})
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/dishes/<int:dish_id>', methods=['DELETE'])
def delete_dish(dish_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("DELETE FROM dishes WHERE id = %s", (dish_id,))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({'message': 'Plat supprimé'})
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'error': str(e)}), 500

# ==================== ORDERS API ====================

@bp.route('/orders', methods=['POST'])
def create_order():
    try:
        data = request.get_json()
        
        if not data.get('client_name') or not data.get('items'):
            return jsonify({'error': 'Nom client et articles requis'}), 400
        
        cur = mysql.connection.cursor()
        
        total_price = 0
        items = data.get('items', [])
        
        for item in items:
            cur.execute("SELECT price FROM dishes WHERE id = %s", (item['dish_id'],))
            dish = cur.fetchone()
            if dish:
                total_price += dish['price'] * item['quantity']
        
        cur.execute("""
            INSERT INTO orders (client_name, client_phone, client_email, total_price)
            VALUES (%s, %s, %s, %s)
        """, (
            data.get('client_name'),
            data.get('client_phone'),
            data.get('client_email'),
            total_price
        ))
        mysql.connection.commit()
        
        order_id = cur.lastrowid
        
        for item in items:
            cur.execute("SELECT price FROM dishes WHERE id = %s", (item['dish_id'],))
            dish = cur.fetchone()
            
            if dish:
                subtotal = dish['price'] * item['quantity']
                cur.execute("""
                    INSERT INTO order_items (order_id, dish_id, quantity, price_at_order, subtotal)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    order_id,
                    item['dish_id'],
                    item['quantity'],
                    dish['price'],
                    subtotal
                ))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({'id': order_id, 'message': 'Commande créée', 'total': float(total_price)}), 201
    except Exception as e:
        mysql.connection.rollback()
        print(f"Erreur: {e}")
        return jsonify({'error': str(e)}), 500

@bp.route('/orders/<int:order_id>', methods=['GET'])
def get_order(order_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM orders WHERE id = %s", (order_id,))
        order = cur.fetchone()
        
        if not order:
            cur.close()
            return jsonify({'error': 'Commande non trouvée'}), 404
        
        cur.execute("""
            SELECT oi.*, d.name, d.description 
            FROM order_items oi
            JOIN dishes d ON oi.dish_id = d.id
            WHERE oi.order_id = %s
        """, (order_id,))
        items = cur.fetchall()
        
        cur.close()
        
        order['items'] = items
        return jsonify(order)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@bp.route('/orders/<int:order_id>/status', methods=['PUT'])
def update_order_status(order_id):
    try:
        data = request.get_json()
        new_status = data.get('status')
        
        if not new_status:
            return jsonify({'error': 'Statut requis'}), 400
        
        valid_statuses = ['pending', 'preparing', 'ready', 'delivered', 'cancelled']
        if new_status not in valid_statuses:
            return jsonify({'error': f'Statut invalide'}), 400
        
        cur = mysql.connection.cursor()
        cur.execute("UPDATE orders SET status = %s WHERE id = %s", (new_status, order_id))
        mysql.connection.commit()
        cur.close()
        
        return jsonify({'message': 'Statut mis à jour'})
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'error': str(e)}), 500

@bp.route('/orders/<int:order_id>/payment', methods=['PUT'])
def process_payment(order_id):
    try:
        data = request.get_json()
        payment_method = data.get('payment_method', 'card')
        
        cur = mysql.connection.cursor()
        
        cur.execute("""
            UPDATE orders 
            SET payment_status = %s, payment_method = %s
            WHERE id = %s
        """, ('completed', payment_method, order_id))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({'message': 'Paiement effectué', 'status': 'completed'})
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'error': str(e)}), 500

# ==================== ADMIN API ====================

@bp.route('/admin/register', methods=['POST'])
def admin_register():
    try:
        data = request.get_json()
        
        if not data.get('username') or not data.get('password'):
            return jsonify({'error': 'Nom d\'utilisateur et mot de passe requis'}), 400
        
        cur = mysql.connection.cursor()
        
        cur.execute("SELECT * FROM admins WHERE username = %s", (data.get('username'),))
        if cur.fetchone():
            cur.close()
            return jsonify({'error': 'Admin existe déjà'}), 409
        
        hashed_password = generate_password_hash(data.get('password'))
        cur.execute("""
            INSERT INTO admins (username, password, email)
            VALUES (%s, %s, %s)
        """, (data.get('username'), hashed_password, data.get('email')))
        
        mysql.connection.commit()
        cur.close()
        
        return jsonify({'message': 'Admin créé avec succès'}), 201
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({'error': str(e)}), 500