from odoo import models, fields

class MaintenanceStage(models.Model):
    _inherit = 'maintenance.stage'

    is_done = fields.Boolean(string="Done Stage")