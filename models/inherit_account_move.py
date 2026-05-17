from odoo import models, fields, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    journal_type = fields.Selection(
        selection=[
            ('sale', 'Sale'),
            ('purchase', 'Purchase'),
            ('cash', 'Cash'),
            ('bank', 'Bank'),
            ('credit', 'Credit Note'),
            ('general', 'General')
        ],
        string="Journal Type",
        related='journal_id.type',
        store=True,
        readonly=True
    )

    default_cash_entry = fields.Boolean(string="Cash Entry", default=False)
    default_bank_entry = fields.Boolean(string="Bank Entry", default=False)

    cash_journal_id = fields.Many2one(
        'account.journal',
        string='Journal',
        domain="[('type', '=', 'cash')]"
    )

    bank_journal_id = fields.Many2one(
        'account.journal',
        string='Journal',
        domain="[('type', '=', 'bank')]"
    )


    @api.onchange('cash_journal_id')
    def _onchange_cash_journal(self):
        if self.cash_journal_id:
            self.journal_id = self.cash_journal_id
            self.default_cash_entry = True
            self.default_bank_entry = False

    @api.onchange('bank_journal_id')
    def _onchange_bank_journal(self):
        if self.bank_journal_id:
            self.journal_id = self.bank_journal_id
            self.default_bank_entry = True
            self.default_cash_entry = False

    project_id = fields.Many2one('project.project', string="Project", readonly=True)

    fetched_task_ids = fields.Many2many('project.task', string="Fetched Tasks", readonly=True)

    is_cleaning_illumination = fields.Boolean(string="Is Cleaning Illumination", readonly=True, default=False)

    project_team = fields.Many2one('project.custom.team', string="Team", readonly=True)

    def action_register_payment(self):
        action = super().action_register_payment()

        if self.move_type == 'out_invoice':
            action['name'] = 'Receive'

        return action

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)

        if self.env.context.get('default_journal_type') == 'cash':
            res['default_cash_entry'] = True
        elif self.env.context.get('default_journal_type') == 'bank':
            res['default_bank_entry'] = True

        return res



