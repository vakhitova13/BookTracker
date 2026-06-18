import pytest
from app import app, get_db
import json

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        with app.app_context():
            conn = get_db()
            conn.execute('DELETE FROM books')
            conn.execute('DELETE FROM users')
            conn.execute('INSERT INTO users (id, username, password) VALUES (1, "testuser", "password")')
            conn.commit()
        yield client

def login(client, username='testuser', password='password'):
    return client.post('/login', data=dict(username=username, password=password), follow_redirects=True)

def test_home_page(client):
    login(client)
    response = client.get('/')
    assert response.status_code == 200

def test_add_book(client):
    login(client)
    response = client.post('/add', data=dict(
        title='Test Book',
        author='Test Author',
        genre='Fiction',
        pages=200,
        status='Хочу прочитать',
        rating=0
    ), follow_redirects=True)
    assert b'Test Book' in response.data

def test_search(client):
    login(client)
    client.post('/add', data=dict(title='Python Book', author='Smith', genre='Tech', pages=100, status='Хочу прочитать', rating=0))
    response = client.get('/search?q=Python')
    assert b'Python Book' in response.data

def test_404(client):
    login(client)
    response = client.get('/edit/9999')
    assert response.status_code == 404

def test_validation(client):
    login(client)
    response = client.post('/add', data=dict(title='', author='', genre='', pages='', status='Хочу прочитать', rating=0))
    assert b'Название книги обязательно' in response.data

def test_filter_by_status(client):
    login(client)
    client.post('/add', data=dict(title='Book1', author='Author1', genre='', pages=100, status='Прочитано', rating=5))
    client.post('/add', data=dict(title='Book2', author='Author2', genre='', pages=100, status='Хочу прочитать', rating=0))
    response = client.get('/filter/Прочитано')
    assert b'Book1' in response.data
    assert b'Book2' not in response.data

def test_book_detail(client):
    login(client)
    client.post('/add', data=dict(title='Detail Book', author='Author', genre='', pages=100, status='Хочу прочитать', rating=0))
    conn = get_db()
    book = conn.execute('SELECT id FROM books WHERE title="Detail Book"').fetchone()
    response = client.get(f'/book/{book["id"]}')
    assert b'Detail Book' in response.data

def test_edit_book(client):
    login(client)
    client.post('/add', data=dict(title='Old Title', author='Author', genre='', pages=100, status='Хочу прочитать', rating=0))
    conn = get_db()
    book = conn.execute('SELECT id FROM books WHERE title="Old Title"').fetchone()
    response = client.post(f'/edit/{book["id"]}', data=dict(
        title='New Title',
        author='Author',
        genre='',
        pages=100,
        status='Хочу прочитать',
        rating=0
    ), follow_redirects=True)
    assert b'New Title' in response.data

def test_delete_book(client):
    login(client)
    client.post('/add', data=dict(title='To Delete', author='Author', genre='', pages=100, status='Хочу прочитать', rating=0))
    conn = get_db()
    book = conn.execute('SELECT id FROM books WHERE title="To Delete"').fetchone()
    response = client.post(f'/delete/{book["id"]}', follow_redirects=True)
    assert b'To Delete' not in response.data