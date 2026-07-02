from flask import Flask
from config import Config
from flask_mysqldb import MySQL

app = Flask(__name__)
app.config.from_object(Config)
mysql = MySQL(app)

from routes import client_routes, admin_routes, api_routes
app.register_blueprint(client_routes.bp)
app.register_blueprint(admin_routes.bp)
app.register_blueprint(api_routes.bp)

@app.route('/')
def index():
    return '''<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width"><title>GesResto</title><link rel="stylesheet" href="/static/css/style.css"></head><body><nav class="navbar"><div class="container"><a href="/" class="navbar-brand">🍽️ GesResto</a><div class="nav-links"><a href="/client">Menu</a><a href="/admin/login">Admin</a></div></div></nav><main class="container"><div class="landing-container"><h1>🍽️ GesResto</h1><p>Système de gestion de restaurant</p><div class="landing-buttons"><a href="/client" class="btn btn-primary">👤 Client</a><a href="/admin/login" class="btn btn-secondary">🔐 Admin</a></div></div></main></body></html>'''

@app.errorhandler(404)
def not_found(e):
    return {'error': 'Page non trouvée'}, 404

@app.errorhandler(500)
def server_error(e):
    return {'error': 'Erreur serveur'}, 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)