from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class MaintenanceMaterialLine(models.Model):
    _name = 'maintenance.material.line'
    _description = 'Maintenance Material Line'

    request_id = fields.Many2one('maintenance.request', ondelete='cascade')
    product_id = fields.Many2one('product.product', required=True)
    currency_id = fields.Many2one(
        'res.currency',
        related='request_id.company_id.currency_id',
        store=True
    )
    quantity = fields.Float(default=1)
    price_unit = fields.Monetary(currency_field='currency_id')
    subtotal = fields.Monetary(compute='_compute_subtotal', currency_field='currency_id', store=True)

    @api.depends('quantity', 'price_unit')
    def _compute_subtotal(self):
        for rec in self:
            rec.subtotal = (rec.quantity or 0.0) * (rec.price_unit or 0.0)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for rec in self:
            rec.price_unit = rec.product_id.lst_price if rec.product_id else 0.0

class MaintenanceRequest(models.Model):
    _inherit = 'maintenance.request'

    request_type = fields.Selection([
        ('internal', 'Internal Use'),
        ('external', 'External Use'),
    ], string='Request Type', default='internal')

    sale_order_id = fields.Many2one('sale.order', string="Sale Order", readonly=True, copy=False)
    partner_id = fields.Many2one('res.partner', string="Customer")

    stage_locked = fields.Boolean(string="Stage Locked", readonly=True, copy=False)

    material_line_ids = fields.One2many(
        'maintenance.material.line',
        'request_id',
        string="Materials"
    )

    material_line_product_count = fields.Integer(
        compute='_compute_material_stats'
    )

    material_line_total_price = fields.Float(
        compute='_compute_material_stats'
    )

    currency_id = fields.Many2one(
        'res.currency',
        related='company_id.currency_id'
    )

    def _compute_material_stats(self):
        for rec in self:
            rec.material_line_product_count = len(rec.material_line_ids)
            rec.material_line_total_price = sum(rec.material_line_ids.mapped('subtotal'))

    def _get_action_view_so_ids(self):
        return self.sale_order_id.ids

    def action_view_sale_order(self):
        so_ids = self._get_action_view_so_ids()

        action_window = {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "name": _("Sales Order"),
            "views": [[False, "list"], [False, "kanban"], [False, "form"]],
            "context": {"create": False, "show_sale": True},
            "domain": [["id", "in", so_ids]],
        }

        if len(so_ids) == 1:
            action_window["views"] = [[False, "form"]]
            action_window["res_id"] = so_ids[0]

        return action_window



    def action_consume_materials(self):
        StockPicking = self.env['stock.picking']
        StockMoveLine = self.env['stock.move.line']

        for request in self:

            if not request.material_line_ids:
                continue

            # ---------------- INTERNAL ----------------
            if request.request_type == 'internal':

                # Source location
                source_location = self.env['stock.location'].search([
                    ('usage', '=', 'internal'),
                    ('company_id', '=', request.company_id.id)
                ], limit=1)

                # Destination location: internal consumption location or fallback to Customers
                dest_location = self.env['stock.location'].search([
                    ('usage', '=', 'internal'),
                    ('name', 'ilike', 'Maintenance Consumption'),
                    ('company_id', '=', request.company_id.id)
                ], limit=1) or self.env.ref('stock.stock_location_customers')

                if not source_location or not dest_location:
                    raise ValidationError(_("Stock locations are not properly configured for company %s") % request.company_id.name)

                # Partner: company itself
                partner_id = request.company_id.partner_id.id

                # Picking type for the company
                warehouse = self.env['stock.warehouse'].search([('company_id', '=', request.company_id.id)], limit=1)
                if not warehouse:
                    raise ValidationError(_("No warehouse configured for company %s") % request.company_id.name)
                picking_type = warehouse.int_type_id
                if not picking_type:
                    raise ValidationError(_("No internal picking type found for company %s") % request.company_id.name)

                # Create Picking
                picking = StockPicking.create({
                    'picking_type_id': picking_type.id,
                    'partner_id': partner_id,
                    'origin': request.name,
                    'location_id': source_location.id,
                    'location_dest_id': dest_location.id,
                    'company_id': request.company_id.id,
                    'move_type': 'direct',
                })

                # Directly create move lines (bypass stock.move)
                for line in request.material_line_ids:
                    if line.quantity <= 0:
                        continue
                    StockMoveLine.create({
                        'picking_id': picking.id,
                        'product_id': line.product_id.id,
                        'product_uom_id': line.product_id.uom_id.id,
                        # 'product_uom_qty': line.quantity,
                        'qty_done': line.quantity,
                        'location_id': source_location.id,
                        'location_dest_id': dest_location.id,
                    })

                # Validate picking (reduces stock)
                picking.button_validate()

                # Lock stage after consumption
                request.stage_locked = True

            # ---------------- EXTERNAL / CUSTOMER ----------------
            else:
                if not request.partner_id:
                    raise ValidationError(_("Please set a customer before consuming external materials."))

                sale_order = self.env['sale.order'].create({
                    'partner_id': request.partner_id.id,
                    'company_id': request.company_id.id,
                })

                for line in request.material_line_ids:
                    self.env['sale.order.line'].create({
                        'order_id': sale_order.id,
                        'product_id': line.product_id.id,
                        'product_uom_qty': line.quantity,
                        'price_unit': line.price_unit,
                    })

                sale_order.action_confirm()
                request.sale_order_id = sale_order.id




    def write(self, vals):

        res = super().write(vals)

        if 'stage_id' in vals:
            for rec in self:

                if rec.stage_id and rec.stage_id.done and not rec.stage_locked:
                    print('run mine')

                    rec.action_consume_materials()
                    rec.stage_locked = True

        return res
