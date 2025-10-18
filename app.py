from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_bcrypt import Bcrypt
from models import db, User, QuizResult
from flask_login import LoginManager, login_required, current_user, UserMixin, logout_user, login_user
from datetime import timedelta
from sqlalchemy import func, desc

app = Flask(__name__)

# 🔧 Konfigurasi koneksi MySQL
app.config['SECRET_KEY'] = 'secretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:admin123..!@localhost/kodland'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=7)  # cookie aktif 7 hari

db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# 🧱 Buat database dan tabel kalau belum ada
with app.app_context():
    db.create_all()




QUESTIONS = [
    {
        "id": 1,
        "question": "Library Python mana yang paling umum digunakan untuk membangun model deep learning?",
        "options": ["NumPy", "Pandas", "TensorFlow", "Matplotlib"],
        "answer": "TensorFlow"
    },
    {
        "id": 2,
        "question": "Apa tujuan dari fungsi train_test_split dari sklearn.model_selection?",
        "options": ["Untuk menormalisasi fitur", "Untuk membagi data menjadi data latih dan data uji", "Untuk memvisualisasikan akurasi model", "Untuk melakukan tuning hyperparameter"],
        "answer": "Untuk membagi data menjadi data latih dan data uji"
    },
    {
        "id": 3,
        "question": "Dalam pembelajaran terawasi (supervised learning), apa yang diberikan ke model saat proses pelatihan?",
        "options": ["Hanya input", "Hanya output", "Input dan output yang sesuai", "Data tanpa label"],
        "answer": "Input dan output yang sesuai"
    },
    {
        "id": 4,
        "question": "Fungsi aktivasi mana yang paling umum digunakan pada layer output untuk klasifikasi biner?",
        "options": ["ReLU", "Sigmoid", "Softmax", "Tanh"],
        "answer": "Sigmoid"
    },
    {
        "id": 5,
        "question": "Dari pilihan berikut, mana yang digunakan untuk mencegah overfitting pada jaringan saraf?",
        "options": ["Meningkatkan learning rate", "Dropout layer", "Mengurangi jumlah epoch", "Memperbesar batch size"],
        "answer": "Dropout layer"
    },
    {
        "id": 6,
        "question": "Apa fungsi dari kode berikut?\nmodel.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])",
        "options": ["Menentukan arsitektur model", "Memuat dataset", "Menyiapkan model untuk pelatihan", "Mengevaluasi performa model"],
        "answer": "Menyiapkan model untuk pelatihan"
    },
    {
        "id": 7,
        "question": "Apa output dari metode .predict() pada sebagian besar model scikit-learn?",
        "options": ["Bobot model", "Label atau nilai prediksi", "Akurasi model", "Loss pelatihan"],
        "answer": "Label atau nilai prediksi"
    },
    {
        "id": 8,
        "question": "Metrik mana yang paling tepat digunakan untuk mengevaluasi model regresi?",
        "options": ["Akurasi", "F1-score", "Mean Squared Error (MSE)", "Recall"],
        "answer": "Mean Squared Error (MSE)"
    },
    {
        "id": 9,
        "question": "Apa yang dimaksud dengan 'epoch' dalam pelatihan model?",
        "options": ["Jumlah sampel per batch", "Jumlah kali model melihat seluruh data pelatihan", "Jumlah neuron dalam layer", "Jadwal penurunan learning rate"],
        "answer": "Jumlah kali model melihat seluruh data pelatihan"
    },
    {
        "id": 10,
        "question": "Dalam Keras, fungsi mana yang digunakan untuk menyimpan model yang sudah dilatih?",
        "options": ["model.export()", "model.save()", "model.store()", "save_model()"],
        "answer": "model.save()"
    }
]


@app.route('/')
@login_required
def home():  # put application's code here
    weather = None
    city = None
    if request.method == 'POST':
        city = request.form.get('city')

        lat, lon = -6.200000, 106.816666
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        response = requests.get(url)
        data = response.json()
        print(data)
        weather = data.get("current_weather", {})
    return render_template('home.html', username=current_user.username, weather=weather)

@app.route('/quiz', methods=['GET', 'POST'])
def quiz():
    if request.method == 'POST':
        score = 0
        for q in QUESTIONS:
            selected = request.form.get(str(q['id']))
            if selected == q['answer']:
                score += 1

        # Save to DB
        result = QuizResult(user_id=current_user.id, score=score)
        db.session.add(result)
        db.session.commit()
        flash("Hasil quiz telah disimpan!", "success")
        return render_template('quiz.html',questions=QUESTIONS,  quiz=QUESTIONS, score=score, submitted=True)

    return render_template('quiz.html',questions=QUESTIONS, quiz=QUESTIONS, submitted=False)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            flash('Login berhasil!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Username atau password salah', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')

        # Simpan ke database
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()

        flash('Registrasi berhasil! Silakan login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    logout_user()
    flash('Logout berhasil.', 'info')
    return redirect(url_for('login'))

@app.route('/scoreboard')
@login_required
def scoreboard():
    subquery = (
        db.session.query(
            QuizResult.user_id,
            func.max(QuizResult.score).label('max_score')
        )
        .group_by(QuizResult.user_id)
        .subquery()
    )
    top_results = (
        db.session.query(User.username, subquery.c.max_score)
        .join(subquery, User.id == subquery.c.user_id)
        .order_by(subquery.c.max_score.desc())
        .limit(15)
        .all()
    )
    return render_template('scoreboard.html', results=top_results)


if __name__ == '__main__':
    app.run(debug=True)
