def device_key(db, device_id, account_number):
    device = db.execute(
        "SELECT d.public_key FROM bank.devices d "
        "JOIN bank.customers c ON c.id = d.customer_id "
        "WHERE d.id = %s AND c.account_number = %s",
        (device_id, account_number),
    ).fetchone()
    return device["public_key"] if device else None
