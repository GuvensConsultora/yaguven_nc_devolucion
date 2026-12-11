from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.misc import clean_context


class AccountMove(models.Model):
    _inherit = "account.move"

    yg_devolucion_picking_id = fields.Many2one(
        "stock.picking",
        string="Devolución de mercadería",
        copy=False,
        readonly=True,
        help="Recepción en el depósito de la sucursal con los productos que devolvió el cliente.",
    )
    yg_puede_devolver = fields.Boolean(compute="_compute_yg_puede_devolver")

    @api.depends("state", "move_type", "pos_order_ids", "yg_devolucion_picking_id", "invoice_line_ids.product_id")
    def _compute_yg_puede_devolver(self):
        for move in self:
            move.yg_puede_devolver = bool(
                move.move_type == "out_refund"
                and move.state == "posted"
                and not move.pos_order_ids  # la caja ya devuelve el stock sola
                and not move.yg_devolucion_picking_id
                and move._yg_lineas_a_devolver()
            )

    def _yg_lineas_a_devolver(self):
        self.ensure_one()
        return self.invoice_line_ids.filtered(
            lambda l: l.display_type == "product" and l.product_id.is_storable and l.quantity > 0
        )

    def _yg_deposito(self):
        self.ensure_one()
        unidad = self.operating_unit_id
        if not unidad:
            raise UserError(_("La nota de crédito %s no tiene sucursal: no sabemos a qué depósito vuelve la mercadería.", self.name))
        deposito = self.env["stock.warehouse"].search(
            [("operating_unit_id", "=", unidad.id), ("company_id", "=", self.company_id.id)]
        )
        if len(deposito) != 1:
            raise UserError(_("La sucursal %s tiene %s depósitos; esperábamos uno solo.", unidad.display_name, len(deposito)))
        return deposito

    def action_yg_devolver_mercaderia(self):
        self.ensure_one()
        if self.yg_devolucion_picking_id:
            return self.action_yg_ver_devolucion()
        if not self.yg_puede_devolver:
            raise UserError(_("Esta nota de crédito no tiene mercadería para devolver."))
        deposito = self._yg_deposito()
        origen = self.partner_id.property_stock_customer or self.env.ref("stock.stock_location_customers")
        destino = deposito.lot_stock_id
        tipo = deposito.in_type_id
        # La pantalla de la NC trae default_move_type='out_refund' en el contexto; en stock.picking
        # move_type es otro campo (entrega directa/de una vez) y el create falla con ese valor.
        picking = self.env["stock.picking"].with_context(clean_context(self.env.context)).create({
            "picking_type_id": tipo.id,
            "partner_id": self.partner_id.id,
            "origin": self.name,
            "location_id": origen.id,
            "location_dest_id": destino.id,
            "company_id": self.company_id.id,
            "move_ids": [
                (0, 0, {
                    "product_id": linea.product_id.id,
                    "product_uom_qty": linea.quantity,
                    "uom_id": linea.product_uom_id.id,
                    "location_id": origen.id,
                    "location_dest_id": destino.id,
                    "picking_type_id": tipo.id,
                    "company_id": self.company_id.id,
                })
                for linea in self._yg_lineas_a_devolver()
            ],
        })
        picking.action_confirm()  # queda lista: la sucursal la valida cuando recibe la mercadería
        self.yg_devolucion_picking_id = picking
        self.message_post(body=Markup(_(
            "Devolución de mercadería creada: %s, en el depósito %s. La sucursal la valida al recibir los productos."
        )) % (picking._get_html_link(), deposito.name))
        picking.message_post(body=Markup(_(
            "Mercadería devuelta por el cliente con la nota de crédito %s. Si devolvió menos, ajustar las cantidades antes de validar."
        )) % self._get_html_link())
        return self.action_yg_ver_devolucion()

    def action_yg_ver_devolucion(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "stock.picking",
            "res_id": self.yg_devolucion_picking_id.id,
            "view_mode": "form",
            "target": "current",
        }
