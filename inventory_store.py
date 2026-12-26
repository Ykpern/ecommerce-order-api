import sqlite3

class Store:

    def __init__(self, path=':memory:'):
        self.db = sqlite3.connect(path)
        self.db.executescript('CREATE TABLE IF NOT EXISTS products(id TEXT PRIMARY KEY,price INTEGER,stock INTEGER);CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,total INTEGER)')

    def product(self, id, price, stock):
        if price < 0 or stock < 0:
            raise ValueError('Invalid product')
        with self.db:
            self.db.execute('INSERT INTO products VALUES(?,?,?)', (id, price, stock))

    def checkout(self, items):
        total = 0
        with self.db:
            for id, quantity in items:
                if quantity <= 0:
                    raise ValueError('Quantity')
                price = self.db.execute('SELECT price FROM products WHERE id=?', (id,)).fetchone()
                changed = self.db.execute('UPDATE products SET stock=stock-? WHERE id=? AND stock>=?', (quantity, id, quantity)).rowcount
                if not changed:
                    raise ValueError('Insufficient inventory')
                total += price[0] * quantity
            return (self.db.execute('INSERT INTO orders(total) VALUES(?)', (total,)).lastrowid, total)
if __name__ == '__main__':
    s = Store()
    s.product('item', 1200, 5)
    print(s.checkout([('item', 2)]))
