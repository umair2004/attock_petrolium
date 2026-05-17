from odoo import models, fields
import re


class CompareAlternativePrintWizard(models.TransientModel):
    _name = 'compare.alternative.print.wizard'
    _description = 'Compare Alternative Lines Print Wizard'

    format = fields.Selection([
        ('pdf', 'PDF'),
        ('xlsx', 'Excel'),
    ], string='Export Format', required=True, default='pdf')

    def _prepare_compare_lines(self, po):
        comp = self.env.company.name
        terms = po.note or None
        remarks = po.remarks or None
        html_field = str(terms)

        text = re.sub(r'<[^>]+>', '', html_field)
        text = text.replace('&nbsp;', '').strip()
        if text == 'None':
            text = None

        po_lines = self.env['purchase.order.line'].search([
            ('order_id', 'in', (po | po.alternative_po_ids).ids),
            ('display_type', '=', False),
        ])


        vendors = list({line.order_id.partner_id for line in po_lines})
        vendor_list = []
        for v in vendors:
            vendor_lines = po_lines.filtered(lambda l: l.order_id.partner_id == v)
            po_currency = vendor_lines[0].order_id.currency_id if vendor_lines else None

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
                'currency': po_currency.name if po_currency else 'PKR',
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
            'terms_check': text,
            'remarks': remarks
        }


    def action_print(self):
        self.ensure_one()
        po = self.env['purchase.order'].browse(self.env.context.get('active_id'))

        if self.format == 'pdf':
            data = self._prepare_compare_lines(po)
            return self.env.ref('attock_petroleum.action_report_compare_po_lines') \
                .report_action(po, data=data)

        elif self.format == 'xlsx':
            return {
                'type': 'ir.actions.act_url',
                'url': f'/purchase/order/xlsx/{po.id}',
                'target': 'self',
            }

    def action_preview(self):
        self.ensure_one()
        po = self.env['purchase.order'].browse(self.env.context.get('active_id'))

        if self.format == 'pdf':
            data = self._prepare_compare_lines(po)
            return self.env.ref('attock_petroleum.action_report_compare_po_lines_preview') \
                .report_action(po, data=data)

