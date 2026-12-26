from inventory_store import Store
s = Store()
s.product('a', 100, 3)
assert s.checkout([('a', 2)])[1] == 200
try:
    s.checkout([('a', 1), ('a', 1)])
except ValueError:
    pass
else:
    raise AssertionError('Invalid checkout')
assert s.checkout([('a', 1)])[1] == 100
print('Transaction tests passed')
