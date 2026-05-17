from odoo import models, fields, api
from odoo.exceptions import ValidationError


class InheritProductTaskType(models.Model):
    _inherit = 'project.task.type'

    is_done = fields.Boolean(string="Is Done", default=False)
    before_done = fields.Boolean(string="Before Done", default=False)

    @api.constrains('is_done')
    def _check_only_one_done_stage(self):
        for record in self:
            if record.is_done:
                if self.sudo().search([
                    ('is_done', '=', True),
                    ('id', '!=', record.id)
                ], limit=1):
                    raise ValidationError("Only one stage can be marked as Done.")

    @api.constrains('before_done')
    def _check_only_one_done_stage(self):
        for record in self:
            if record.before_done:
                if self.sudo().search([
                    ('before_done', '=', True),
                    ('id', '!=', record.id)
                ], limit=1):
                    raise ValidationError("Only one stage can be marked as Before Done.")