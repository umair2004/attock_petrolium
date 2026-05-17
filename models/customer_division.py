from odoo import models, fields

class CustomerDivision(models.Model):
    _name = 'customer.division'
    _description = 'Customer Region'

    name = fields.Char(required=True)
    partner_id = fields.Many2one(
        'res.partner',
        string="Customer",
        required=True,
        ondelete='restrict'
    )

    tax_id = fields.Many2one(
        'account.tax',
        string="Default Tax",
        domain=[('type_tax_use', 'in', ['sale', 'purchase'])]
    )

    site_ids = fields.One2many(
        'customer.site',
        'division_id',
        string="Sites"
    )

    site_count = fields.Integer(
        string="Site Count",
        compute='_compute_site_count'
    )

    def _compute_site_count(self):
        for rec in self:
            rec.site_count = len(rec.site_ids)

    project_id = fields.Many2one(
        'project.project',
        string="Project"
    )