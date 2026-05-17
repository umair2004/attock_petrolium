from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    strn = fields.Char(string='STRN', help="Sales Tax Registration Number")

    division_ids = fields.One2many(
        'customer.division',
        'partner_id',
        string="Regions"
    )

    site_ids = fields.One2many(
        "customer.site",
        "partner_id",
        string="Sites"
    )

    division_count = fields.Integer(
        string="Region Count",
        compute='_compute_division_count'
    )

    def _compute_division_count(self):
        for rec in self:
            rec.division_count = len(rec.division_ids)