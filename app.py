from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from functools import wraps
import hashlib
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_in_production'

# ---------- Вспомогательные функции ----------
def get_db():
    conn = sqlite3.connect('books.db')
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ---------- Маршруты аутентификации ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            flash('Имя пользователя и пароль обязательны.', 'danger')
            return render_template('register.html')
        
        if len(username) < 3:
            flash('Имя пользователя должно содержать минимум 3 символа.', 'danger')
            return render_template('register.html')
        
        if len(password) < 4:
            flash('Пароль должен содержать минимум 4 символа.', 'danger')
            return render_template('register.html')
        
        hashed_password = hash_password(password)
        conn = get_db()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)',
                         (username, hashed_password))
            conn.commit()
            flash('Регистрация успешна! Теперь войдите в систему.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Пользователь с таким именем уже существует.', 'danger')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        if not username or not password:
            flash('Введите имя пользователя и пароль.', 'danger')
            return render_template('login.html')
        
        hashed_password = hash_password(password)
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username=? AND password=?',
                            (username, hashed_password)).fetchone()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Добро пожаловать, {username}!', 'success')
            return redirect(url_for('index'))
        flash('Неверное имя пользователя или пароль.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы.', 'info')
    return redirect(url_for('login'))

# ---------- Основные маршруты для книг ----------
@app.route('/')
@login_required
def index():
    conn = get_db()
    books = conn.execute('SELECT * FROM books WHERE user_id=? ORDER BY id DESC', 
                         (session['user_id'],)).fetchall()
    
    stats = {
        'total': len(books),
        'want': 0,
        'reading': 0,
        'read': 0
    }
    for book in books:
        if book['status'] == 'Хочу прочитать':
            stats['want'] += 1
        elif book['status'] == 'Читаю':
            stats['reading'] += 1
        elif book['status'] == 'Прочитано':
            stats['read'] += 1
    
    return render_template('index.html', books=books, stats=stats)

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_book():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        author = request.form.get('author', '').strip()
        genre = request.form.get('genre', '').strip()
        pages = request.form.get('pages', '').strip()
        status = request.form.get('status', 'Хочу прочитать')
        rating = request.form.get('rating', 0)
        
        if not title:
            flash('Название книги обязательно.', 'danger')
            return render_template('add_book.html')
        
        if not author:
            flash('Имя автора обязательно.', 'danger')
            return render_template('add_book.html')
        
        if pages and not pages.isdigit():
            flash('Количество страниц должно быть числом.', 'danger')
            return render_template('add_book.html')
        
        pages = int(pages) if pages else 0
        
        # ПРОВЕРКА ОЦЕНКИ УДАЛЕНА! Можно ставить 0 или любую оценку
        # rating может быть 0, 1, 2, 3, 4, 5 - всё работает
        
        conn = get_db()
        conn.execute('''INSERT INTO books (title, author, genre, pages, status, rating, user_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)''',
                     (title, author, genre, pages, status, rating, session['user_id']))
        conn.commit()
        flash(f'Книга "{title}" успешно добавлена!', 'success')
        return redirect(url_for('index'))
    
    return render_template('add_book.html')

@app.route('/edit/<int:book_id>', methods=['GET', 'POST'])
@login_required
def edit_book(book_id):
    conn = get_db()
    book = conn.execute('SELECT * FROM books WHERE id=? AND user_id=?',
                        (book_id, session['user_id'])).fetchone()
    
    if not book:
        flash('Книга не найдена или у вас нет прав доступа.', 'danger')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        author = request.form.get('author', '').strip()
        genre = request.form.get('genre', '').strip()
        pages = request.form.get('pages', '').strip()
        status = request.form.get('status', 'Хочу прочитать')
        rating = request.form.get('rating', 0)
        
        if not title:
            flash('Название книги обязательно.', 'danger')
            return render_template('edit_book.html', book=book)
        
        if not author:
            flash('Имя автора обязательно.', 'danger')
            return render_template('edit_book.html', book=book)
        
        if pages and not pages.isdigit():
            flash('Количество страниц должно быть числом.', 'danger')
            return render_template('edit_book.html', book=book)
        
        pages = int(pages) if pages else 0
        
        # ПРОВЕРКА ОЦЕНКИ УДАЛЕНА!
        
        conn.execute('''UPDATE books SET title=?, author=?, genre=?, pages=?, status=?, rating=?
                        WHERE id=?''', (title, author, genre, pages, status, rating, book_id))
        conn.commit()
        flash(f'Книга "{title}" успешно обновлена!', 'success')
        return redirect(url_for('index'))
    
    return render_template('edit_book.html', book=book)

@app.route('/delete/<int:book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    conn = get_db()
    book = conn.execute('SELECT title FROM books WHERE id=? AND user_id=?',
                        (book_id, session['user_id'])).fetchone()
    if not book:
        flash('Книга не найдена или у вас нет прав доступа.', 'danger')
        return redirect(url_for('index'))
    
    conn.execute('DELETE FROM books WHERE id=? AND user_id=?', (book_id, session['user_id']))
    conn.commit()
    flash(f'Книга "{book["title"]}" удалена.', 'success')
    return redirect(url_for('index'))

@app.route('/search')
@login_required
def search():
    query = request.args.get('q', '').strip()
    conn = get_db()
    
    if query:
        books = conn.execute('''SELECT * FROM books WHERE user_id=?
                                AND (title LIKE ? OR author LIKE ?)
                                ORDER BY id DESC''',
                             (session['user_id'], f'%{query}%', f'%{query}%')).fetchall()
    else:
        books = []
        flash('Введите поисковый запрос.', 'info')
    
    return render_template('search_results.html', books=books, query=query)

@app.route('/filter/<status>')
@login_required
def filter_by_status(status):
    valid_statuses = ['Хочу прочитать', 'Читаю', 'Прочитано']
    if status not in valid_statuses:
        flash('Неверный статус.', 'danger')
        return redirect(url_for('index'))
    
    conn = get_db()
    books = conn.execute('SELECT * FROM books WHERE user_id=? AND status=? ORDER BY id DESC',
                         (session['user_id'], status)).fetchall()
    
    stats = {
        'total': len(books),
        'want': 0,
        'reading': 0,
        'read': 0
    }
    for book in books:
        if book['status'] == 'Хочу прочитать':
            stats['want'] += 1
        elif book['status'] == 'Читаю':
            stats['reading'] += 1
        elif book['status'] == 'Прочитано':
            stats['read'] += 1
    
    return render_template('index.html', books=books, stats=stats, current_filter=status)

@app.route('/book/<int:book_id>')
@login_required
def book_detail(book_id):
    conn = get_db()
    book = conn.execute('SELECT * FROM books WHERE id=? AND user_id=?',
                        (book_id, session['user_id'])).fetchone()
    
    if not book:
        flash('Книга не найдена или у вас нет прав доступа.', 'danger')
        return redirect(url_for('index'))
    
    return render_template('book_detail.html', book=book)

# ---------- Обработчики ошибок ----------
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500

if __name__ == '__main__':
    if not os.path.exists('books.db'):
        from init_db import init_database
        init_database()
    app.run(debug=True, host='0.0.0.0', port=5000)