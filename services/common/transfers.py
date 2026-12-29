PUBLIC_FIELDS = ("id", "from_account", "to_account", "amount_paise", "settled_at")


def public_view(transfer):
    return {field: transfer[field] for field in PUBLIC_FIELDS}
