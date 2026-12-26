"""Atomic stock reservation ledger with duplicate order detection."""

from copy import deepcopy

class StockLedger:
    def __init__(self,products):
        self.stock={p["id"]:p["stock"] for p in products}
        self.price={p["id"]:p["price"] for p in products}
        self.orders={}
    def reserve(self,order):
        key=order["id"]
        if key in self.orders: return self.orders[key]
        totals={}
        for item in order["items"]:
            product=item["id"]; quantity=item["quantity"]
            if product not in self.stock or type(quantity) is not int or quantity<=0: raise ValueError("Invalid product")
            totals[product]=totals.get(product,0)+quantity
        if any(self.stock[p]<n for p,n in totals.items()):
            result={"id":key,"status":"rejected","total":0}
        else:
            for p,n in totals.items(): self.stock[p]-=n
            result={"id":key,"status":"reserved","total":sum(self.price[p]*n for p,n in totals.items())}
        self.orders[key]=result
        return result

def analyze(data):
    ledger=StockLedger(data["products"])
    records=[ledger.reserve(order) for order in data["orders"]]
    return {"orders":records,"stock":ledger.stock,"revenue":sum(x["total"] for x in ledger.orders.values())}
