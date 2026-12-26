"""Execute a multi-order checkout workload, record successful and rejected transactions, and verify inventory and revenue totals after rollback."""
from app import Store

def run(data):
    store = Store()
    records = []
    for p in data['products']:
        store.product(p['id'], p['price'], p['stock'])
    for order in data['orders']:
        try:
            id, total = store.checkout([(i['id'], i['quantity']) for i in order['items']])
            records.append({'request': order['id'], 'order_id': id, 'total': total, 'status': 'confirmed'})
        except ValueError as exc:
            records.append({'request': order['id'], 'status': 'rejected', 'reason': str(exc)})
    stock = {id: n for id, n in store.db.execute('SELECT id,stock FROM products ORDER BY id')}
    return {'orders': records, 'remaining_stock': stock, 'revenue_minor': sum((r.get('total', 0) for r in records)), 'confirmed': sum((r['status'] == 'confirmed' for r in records))}
