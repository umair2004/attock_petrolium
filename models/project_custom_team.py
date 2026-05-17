from odoo import models, fields, api

class ProjectCustomTeam(models.Model):
    _name = 'project.custom.team'
    _description = 'Project Team'
    _order = 'sequence, name'

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
    sequence = fields.Integer()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('sequence'):
                max_seq = self.search([], order='sequence desc', limit=1).sequence
                vals['sequence'] = (max_seq or 0) + 1
        return super().create(vals_list)