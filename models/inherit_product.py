from odoo import models, fields, api
from odoo.exceptions import ValidationError
import re

class ProductTemplate(models.Model):
    _inherit = "product.template"

    #Set default_code field as readonly
    default_code = fields.Char(readonly=True)

    is_cleaning = fields.Boolean(default=False)
    is_illumination = fields.Boolean(default=False)

    @api.constrains('is_cleaning')
    def _check_unique_cleaning(self):
        for record in self:
            if record.is_cleaning:
                # Search for other product in same company with is_cleaning = True
                existing = self.search([
                    ('id', '!=', record.id),
                    ('is_cleaning', '=', True),
                    ('company_id', '=', record.company_id.id),
                ], limit=1)
                if existing:
                    raise ValidationError(
                        f"A Cleaning product already exists for company "
                        f"'{record.company_id.name}': '{existing.name}'.    "
                    )

    @api.constrains('is_illumination')
    def _check_unique_illumination(self):
        for record in self:
            if record.is_illumination:
                # Search for other product in same company with is_illumination = True
                existing = self.search([
                    ('id', '!=', record.id),
                    ('is_illumination', '=', True),
                    ('company_id', '=', record.company_id.id),
                ], limit=1)
                if existing:
                    raise ValidationError(
                        f"An Illumination product already exists for company "
                        f"'{record.company_id.name}': '{existing.name}'."
                    )

    @api.model
    def create(self, vals):
        # Handle batch create (list of dicts)
        if isinstance(vals, list):
            records = []
            for v in vals:
                records.append(self._create_single_product(v))
            return self.browse([r.id for r in records if r.id])
        else:
            return self._create_single_product(vals)

    def _create_single_product(self, vals):
        # Check category_code exists
        # if 'categ_id' in vals and vals['categ_id']:
        #     category = self.env['product.category'].browse(vals['categ_id'])
            # if not category.category_code:
            #     return
                # raise ValidationError(
                #     f"Category Code must be set for the product's category '{category.name}'!"
                # )

        # Create product
        product = super(ProductTemplate, self).create(vals)

        # Auto-generate default_code if empty
        if not product.default_code and product.categ_id and product.categ_id.category_code:
            cat_code = product.categ_id.category_code

            # Find last product in this category
            last_product = self.search([
                ('categ_id', '=', product.categ_id.id),
                ('default_code', 'like', f"{cat_code}-%")
            ], order='default_code desc', limit=1)

            if last_product and last_product.default_code:
                m = re.search(r'(\d+)$', last_product.default_code)
                last_num = int(m.group(1)) if m else 0
            else:
                last_num = 0

            new_num = last_num + 1
            product.default_code = f"{cat_code}-{str(new_num).zfill(6)}"

        return product