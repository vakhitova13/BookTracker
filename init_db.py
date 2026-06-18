import sqlite3
import os

def init_database():
    if os.path.exists('books.db'):
        os.remove('books.db')
    
    conn = sqlite3.connect('books.db')
    
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )''')
    
    conn.execute('''CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    genre TEXT,
                    pages INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'Хочу прочитать',
                    rating INTEGER DEFAULT 0,
                    user_id INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )''')
    
    conn.execute('CREATE INDEX IF NOT EXISTS idx_books_user_id ON books(user_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_books_status ON books(status)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_books_title ON books(title)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_books_author ON books(author)')
    
    conn.commit()
    conn.close()
    print("База данных успешно создана!")

if __name__ == '__main__':
    init_database()