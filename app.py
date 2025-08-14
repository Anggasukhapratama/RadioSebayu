import os
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_pymongo import PyMongo
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import bcrypt
from bson.objectid import ObjectId
from dotenv import load_dotenv

# --- INISIALISASI ---
load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
app.config["MONGO_URI"] = os.getenv("MONGO_URI")

mongo = PyMongo(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' # Arahkan ke halaman login jika akses ditolak

# --- MODEL PENGGUNA UNTUK LOGIN ---
class User(UserMixin):
    def __init__(self, user_data):
        self.id = str(user_data['_id'])
        self.username = user_data['username']

@login_manager.user_loader
def load_user(user_id):
    u = mongo.db.users.find_one({'_id': ObjectId(user_id)})
    if not u:
        return None
    return User(u)

# --- RUTE UNTUK PENDENGAR (HALAMAN UTAMA) ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def api_status():
    """API untuk memberikan status radio (LIVE/AUTODJ) dan playlist."""
    settings = mongo.db.settings.find_one()
    if not settings:
        # Jika belum ada setting, buat default ke mode LIVE
        settings = {'mode': 'LIVE'}
        mongo.db.settings.insert_one(settings)
    
    if settings.get('mode') == 'AUTO_DJ':
        songs = list(mongo.db.playlist.find({}, {'_id': 0, 'title': 1, 'artist': 1, 'url': 1}))
        return jsonify({'mode': 'AUTO_DJ', 'playlist': songs})
    else:
        return jsonify({'mode': 'LIVE'})

# --- RUTE UNTUK OTENTIKASI ADMIN ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        user = mongo.db.users.find_one({'username': request.form.get('username')})
        if user and bcrypt.checkpw(request.form.get('password').encode('utf-8'), user['password']):
            user_obj = User(user)
            login_user(user_obj)
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Username atau Password salah.", 'danger')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# --- RUTE UNTUK HALAMAN ADMIN ---
@app.route('/admin')
@login_required
def admin_dashboard():
    playlist = list(mongo.db.playlist.find())
    settings = mongo.db.settings.find_one() or {'mode': 'LIVE'}
    return render_template('admin.html', playlist=playlist, settings=settings)

@app.route('/admin/switch_mode', methods=['POST'])
@login_required
def switch_mode():
    new_mode = request.form.get('mode')
    if new_mode in ['LIVE', 'AUTO_DJ']:
        mongo.db.settings.update_one({}, {'$set': {'mode': new_mode}}, upsert=True)
        flash(f'Mode siaran berhasil diubah ke {new_mode}', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/playlist/add', methods=['POST'])
@login_required
def add_song():
    title = request.form.get('title')
    artist = request.form.get('artist')
    url = request.form.get('url')
    if title and artist and url:
        mongo.db.playlist.insert_one({'title': title, 'artist': artist, 'url': url})
        flash('Lagu berhasil ditambahkan ke playlist Auto DJ.', 'success')
    else:
        flash('Semua field harus diisi.', 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/playlist/delete/<song_id>', methods=['POST'])
@login_required
def delete_song(song_id):
    mongo.db.playlist.delete_one({'_id': ObjectId(song_id)})
    flash('Lagu berhasil dihapus dari playlist.', 'success')
    return redirect(url_for('admin_dashboard'))

# --- MENJALANKAN APLIKASI ---
if __name__ == '__main__':
    app.run(debug=True, port=5000)