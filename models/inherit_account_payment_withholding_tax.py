from odoo import models, fields, api

class AccountPaymentRegisterWithholdingLine(models.TransientModel):  # <- TransientModel
    _inherit = 'account.payment.register.withholding.line'

    rate = fields.Float(
        string='Rate (%)'
    )


    @api.onchange('rate', 'base_amount')
    def _compute_amount_from_rate(self):
        for line in self:
            if line.rate and line.base_amount:
                line.amount = line.base_amount * line.rate
            else:
                line.amount = 0.0




class AccountPaymentWithholdingLine(models.Model):
    _inherit = 'account.payment.withholding.line'

    rate = fields.Float(
        string='Rate (%)'
    )