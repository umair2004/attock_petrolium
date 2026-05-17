from odoo import models, fields, api
from dateutil.relativedelta import relativedelta

FREQ_MAP = {
    'monthly': 1,
    'bimonthly': 2,
    'quarterly': 3,
}


class ChangeServicesWizard(models.TransientModel):
    _name = "change.services.wizard"
    _description = "Change Services Wizard"

    task_id = fields.Many2one('project.task', required=True)

    custom_cleaning = fields.Boolean(string="Cleaning")
    cleaning_frequency = fields.Selection([
        ('monthly', 'Monthly'),
        ('bimonthly', 'Bi-Monthly'),
        ('quarterly', 'Quarterly')
    ], string="Cleaning Frequency")

    custom_illumination = fields.Boolean(string="Illumination")
    illumination_frequency = fields.Selection([
        ('monthly', 'Monthly'),
        ('bimonthly', 'Bi-Monthly'),
        ('quarterly', 'Quarterly')
    ], string="Illumination Frequency")

    def _compute_next(self, base_date, old_freq, new_freq):
        old_months = FREQ_MAP.get(old_freq, 0)
        new_months = FREQ_MAP.get(new_freq, 0)

        if not new_months or not base_date:
            return False

        diff = new_months - old_months
        return base_date + relativedelta(months=diff)



    def action_confirm(self):
        self.ensure_one()

        task = self.task_id
        site = task.site_id

        vals = {}
        site_vals = {}

        if self.cleaning_frequency or self.custom_cleaning:
            site_vals['custom_cleaning'] = self.custom_cleaning
            site_vals['cleaning_frequency'] = self.cleaning_frequency

            vals['custom_cleaning'] = self.custom_cleaning
            vals['cleaning_frequency'] = self.cleaning_frequency

            if self.custom_cleaning and self.cleaning_frequency:
                base = site.next_cleaning_task_date
                site_vals['next_cleaning_task_date'] = self._compute_next(
                    base,
                    site.cleaning_frequency,
                    self.cleaning_frequency
                )
            elif not self.custom_cleaning:
                site_vals['next_cleaning_task_date'] = False

        if self.illumination_frequency or self.custom_illumination:
            site_vals['custom_illumination'] = self.custom_illumination
            site_vals['illumination_frequency'] = self.illumination_frequency

            vals['custom_illumination'] = self.custom_illumination
            vals['illumination_frequency'] = self.illumination_frequency

            if self.custom_illumination and self.illumination_frequency:
                base = task.next_illumination_task_date
                site_vals['next_illumination_task_date'] = self._compute_next(
                    base,
                    task.illumination_frequency,
                    self.illumination_frequency
                )
            elif not self.custom_illumination:
                site_vals['next_illumination_task_date'] = False


        if vals:
            task.write(vals)

        if site_vals:
            site.write(site_vals)

        return {'type': 'ir.actions.act_window_close'}