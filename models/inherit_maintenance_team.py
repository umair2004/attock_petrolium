from odoo import models, fields

class MaintenanceTeam(models.Model):
    _inherit = 'maintenance.team'

    employee_ids = fields.Many2many(
        'hr.employee', string='Employees',
        help='Employees assigned to this team'
    )