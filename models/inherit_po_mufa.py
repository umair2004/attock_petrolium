from odoo import models, api, fields
import re

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    remarks = fields.Text(
        string="Remarks",
        help="Add any notes or remarks for this purchase order",
        readonly=False
    )

    def has_visible_text(self, html_field):
        if not html_field:  # handles None or empty string
            return False
        # Ensure html_field is a string
        html_field = str(html_field)
        # Remove all HTML tags
        text = re.sub(r'<[^>]+>', '', html_field)
        # Remove non-breaking spaces and strip
        text = text.replace('&nbsp;', '').strip()
        # Return True only if there is actual visible text
        return bool(text)


    def _prepare_compare_lines(self):
        self.ensure_one()
        comp = self.env.company.name
        terms = self.note or None
        html_field = str(terms)

        text = re.sub(r'<[^>]+>', '', html_field)
        text = text.replace('&nbsp;', '').strip()
        if text == 'None':
            text = None
        print(type(text))

        po_lines = self.env['purchase.order.line'].search([
            ('order_id', 'in', (self | self.alternative_po_ids).ids),
            ('display_type', '=', False),
        ])


        vendors = list({line.order_id.partner_id for line in po_lines})
        vendor_list = []
        for v in vendors:
            vendor_lines = po_lines.filtered(lambda l: l.order_id.partner_id == v)

            # Compute total tax amount for vendor
            total_tax = 0.0
            for line in vendor_lines:
                if line.tax_ids:
                    # compute_all returns a dict with 'taxes' list containing amount for each tax
                    taxes = line.tax_ids.compute_all(
                        line.price_unit, line.order_id.currency_id, line.product_qty, product=line.product_id,
                        partner=line.order_id.partner_id
                    )
                    total_tax += sum(t['amount'] for t in taxes['taxes'])

            vendor_list.append({
                'id': int(v.id),
                'name': v.name,
                'currency': v.company_id.currency_id.name or 'PKR',
                'tax_amount': float(total_tax),
            })

        products = {}
        found_tax_rate = 0.0
        for line in po_lines:
            if not found_tax_rate and line.tax_ids:
                found_tax_rate = line.tax_ids[0].amount
            product_id = line.product_id.id
            vendor_id = line.order_id.partner_id.id
            products.setdefault(product_id, {})[vendor_id] = {
                'product_name': line.product_id.display_name,
                'uom': line.product_uom_id.name,
                'qty': float(line.product_qty),
                'rate': float(line.price_unit),
                'amount': float(line.price_subtotal),
                'tax_rate': found_tax_rate
            }

        return {
            'comp': comp,
            'products': products,
            'vendor_list': vendor_list,
            'terms': terms,
            'terms_check': text
        }

    def action_print_compare_alternative_lines(self):
        self.ensure_one()
        data = self._prepare_compare_lines()
        return self.env.ref('attock_petroleum.action_report_compare_po_lines') \
            .report_action(self, data=data)

