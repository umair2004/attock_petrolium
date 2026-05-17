from odoo import models, fields
from collections import defaultdict

class ResCompany(models.Model):
    _inherit = 'res.company'

    strn = fields.Char(string='STRN', help="Company Sales Tax Registration Number")

    # def stock_value(self, accounts_by_product=None, at_date=None):
    #     self.ensure_one()
    #     value_by_account = defaultdict(float)
    #
    #     if not accounts_by_product:
    #         accounts_by_product = self._get_accounts_by_product()
    #
    #     for product, accounts in accounts_by_product.items():
    #
    #         if product.categ_id.no_accounting:
    #             continue
    #
    #         account = accounts['valuation']
    #         product_value = product.with_context(to_date=at_date).total_value
    #         value_by_account[account] += product_value
    #
    #     return value_by_account


    def _get_accounts_by_product(self, products=None):
        if not products:
            products = self.env['product.product'].with_company(self).search([
                ('is_storable', '=', True),
                ('categ_id.no_accounting', '=', False)
            ])
        else:
            products = products.filtered(lambda p: not p.categ_id.no_accounting)

        accounts_by_product = {}

        for product in products:
            accounts = product._get_product_accounts()
            accounts_by_product[product] = {
                'valuation': accounts['stock_valuation'],
                'variation': accounts['stock_variation'],
                'expense': accounts['expense'],
            }

        return accounts_by_product
