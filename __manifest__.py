{
    "name": "Yagüven — Devolución de mercadería desde la nota de crédito",
    "version": "20.0.1.0.1",
    "category": "Accounting",
    "summary": "Botón «Devolver mercadería» en la nota de crédito: crea la recepción en el depósito de la sucursal.",
    "description": """
Para notas de crédito hechas desde Facturación (por ejemplo, sobre facturas del sistema anterior,
que no tienen remito para devolver): crea una recepción desde el cliente al depósito de la sucursal
de la nota de crédito, con sus productos y cantidades. Queda lista; la sucursal la valida al recibir.
Las notas de crédito de la caja no lo muestran: la caja ya devuelve el stock.
""",
    "author": "Yagüven C.G.",
    "website": "https://yaguven.com",
    "license": "LGPL-3",
    "depends": ["account", "stock", "point_of_sale", "yaguven_operating_unit"],
    "data": ["views/account_move_views.xml"],
    "installable": True,
}
