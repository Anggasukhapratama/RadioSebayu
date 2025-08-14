import os
from pymongo import MongoClient
from bson.objectid import ObjectId
from getpass import getpass
import bcrypt
from dotenv import load_dotenv

# Muat variabel dari .env
load_dotenv()

# Koneksi ke MongoDB
mongo_uri = os.getenv("MONGO_URI")
if not mongo_uri:
    print("Error: MONGO_URI tidak ditemukan di file .env")
    exit()

client = MongoClient(mongo_uri)
db = client.get_default_database() # Mengambil nama DB dari URI
users_collection = db.users

def create_admin_user():
    """Membuat pengguna admin pertama."""
    print("--- Membuat Akun Admin Radio ---")
    
    # Cek apakah sudah ada admin
    if users_collection.count_documents({}) > 0:
        overwrite = input("Akun admin sudah ada. Apakah Anda ingin menimpanya? (y/n): ").lower()
        if overwrite != 'y':
            print("Pembuatan akun dibatalkan.")
            return

    username = input("Masukkan username admin baru: ")
    while True:
        password = getpass("Masukkan password admin baru: ")
        password_confirm = getpass("Konfirmasi password: ")
        if password == password_confirm:
            break
        else:
            print("Password tidak cocok. Silakan coba lagi.")

    # Hash password sebelum disimpan
    hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    
    # Hapus user lama jika ada
    users_collection.delete_many({})
    
    # Simpan user baru
    users_collection.insert_one({
        'username': username,
        'password': hashed_password
    })
    
    print("\nAkun admin berhasil dibuat!")
    print(f"Username: {username}")
    print("Jalankan 'python app.py' dan login dengan akun ini.")

if __name__ == '__main__':
    create_admin_user()