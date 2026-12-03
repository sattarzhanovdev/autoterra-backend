"""Resolve imported availability against physical stock, without inventing stock."""


def quantity_status(quantity):
    return "inStock" if quantity > 5 else "low" if quantity > 0 else "outOfStock"


def imported_stock_status(quantity, status=None):
    # A report's blanket "on order" must not hide stock already on the shelf.
    if status is None or (quantity > 0 and status == "onOrder"):
        return quantity_status(quantity)
    if quantity == 0 and status in ("inStock", "low"):
        return "outOfStock"
    return status
