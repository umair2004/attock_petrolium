from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ProductCategory(models.Model):
    _inherit = 'product.category'

    category_code = fields.Char(string="Category Code")

    no_accounting = fields.Boolean(
        string="Stock Only - No Accounting",
        default=False,
        help="If checked, products in this category will not create GL entries on stock operations."
    )

    @api.constrains('category_code')
    def _check_unique_category_code(self):
        for record in self:
            if record.category_code:
                domain = [('category_code', '=', record.category_code)]
                domain += [('id', '!=', record.id)]
                existing = self.search(domain, limit=1)
                if existing:
                    raise ValidationError("Category Code must be unique!")

    @api.constrains('category_code')
    def _check_readonly_after_set(self):
        for record in self:
            if record.id:
                old = self.browse(record.id).category_code
                if old and record.category_code != old:
                    raise ValidationError("Category Code cannot be changed once set!")