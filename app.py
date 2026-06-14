from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)


DB_CONFIG = {
    'host': 'localhost',
    'database': 'kalkulator_db',
    'user': 'root',      
    'password': 'sultan123',      
    'port': 3306
}

# Fungsi untuk koneksi database
def get_db_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"❌ Error koneksi MySQL: {e}")
        return None

# Inisialisasi tabel jika belum ada
def init_database():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS riwayat_kalkulator (
                id INT AUTO_INCREMENT PRIMARY KEY,
                ekspresi TEXT NOT NULL,
                hasil DOUBLE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        cursor.close()
        conn.close()
        print("✅ Database dan tabel siap digunakan!")
    else:
        print("⚠️  Peringatan: Tidak dapat terhubung ke MySQL. Aplikasi akan berjalan dalam mode offline.")

# Route halaman utama
@app.route('/')
def index():
    return render_template('index.html')

# Endpoint untuk cek kesehatan server
@app.route('/health', methods=['GET'])
def health_check():
    conn = get_db_connection()
    if conn:
        conn.close()
        return jsonify({'status': 'ok', 'database': 'connected'}), 200
    return jsonify({'status': 'ok', 'database': 'disconnected'}), 200

# Endpoint untuk menyimpan perhitungan
@app.route('/simpan', methods=['POST'])
def simpan_perhitungan():
    data = request.json
    ekspresi = data.get('ekspresi')
    hasil = data.get('hasil')
    
    if not ekspresi or hasil is None:
        return jsonify({'error': 'Data tidak lengkap'}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database tidak tersedia'}), 503
    
    try:
        cursor = conn.cursor()
        query = "INSERT INTO riwayat_kalkulator (ekspresi, hasil) VALUES (%s, %s)"
        cursor.execute(query, (ekspresi, hasil))
        conn.commit()
        record_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return jsonify({
            'message': 'Data tersimpan',
            'id': record_id,
            'status': 'success'
        }), 200
    except Error as e:
        return jsonify({'error': f'Gagal menyimpan: {str(e)}'}), 500

# Endpoint untuk mengambil riwayat
@app.route('/riwayat', methods=['GET'])
def ambil_riwayat():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database tidak tersedia'}), 503
    
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, ekspresi, hasil, created_at FROM riwayat_kalkulator ORDER BY created_at DESC LIMIT 50")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        # Format data untuk frontend
        riwayat = []
        for row in rows:
            riwayat.append({
                'id': row['id'],
                'ekspresi': row['ekspresi'],
                'hasil': row['hasil'],
                'timestamp': row['created_at'].strftime('%Y-%m-%d %H:%M:%S') if row['created_at'] else None
            })
        
        return jsonify({'riwayat': riwayat}), 200
    except Error as e:
        return jsonify({'error': f'Gagal mengambil data: {str(e)}'}), 500

if __name__ == '__main__':
    init_database()
    app.run(debug=True, host='0.0.0.0', port=5000)