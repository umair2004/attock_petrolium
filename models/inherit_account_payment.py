from odoo import models, fields

class AccountPayment(models.Model):
    _inherit = "account.payment"

    display_state = fields.Char(
        string="Payment Status",
        # compute="_compute_display_state",
        store=False,
    )

    # def _compute_display_state(self):
    #     for rec in self:
    #         if rec.payment_type == 'inbound' and rec.state == 'paid':
    #             rec.display_state = 'Received'
    #         else:
    #             rec.display_state = dict(rec._fields['state'].selection).get(rec.state, rec.state)