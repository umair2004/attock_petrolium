from odoo import models, fields, api
from odoo.exceptions import ValidationError
from dateutil.relativedelta import relativedelta




class CustomerSite(models.Model):
    _name = 'customer.site'
    _description = 'Customer Site'








    name = fields.Char(required=True)
    area = fields.Char(string="Area")

    last_cleaning_task_date = fields.Date(string="Last Cleaning Date")
    last_illumination_task_date = fields.Date(string="Last Illumination Date")

    next_cleaning_task_date = fields.Date(string="Next Cleaning Date", tracking=True)
    next_illumination_task_date = fields.Date(string="Next Illumination Date", tracking=True)

    is_auto_generated = fields.Boolean(default=False)

    division_id = fields.Many2one(
        'customer.division',
        string="Region",
        required=True,
        ondelete='cascade'
    )

    partner_id = fields.Many2one(
        "res.partner",
        string="Customer",
        related="division_id.partner_id",
        store=True,
        readonly=True
    )

    task_ids = fields.One2many(
        'project.task',
        'site_id',
        string="Tasks"
    )

    task_count = fields.Integer(
        string="Tasks",
        compute="_compute_task_count"
    )

    tax_id = fields.Many2one(
        'account.tax',
        string="Default Tax",
        domain=[('type_tax_use', 'in', ['sale', 'purchase'])]
    )

    custom_cleaning = fields.Boolean(string="Cleaning")

    cleaning_frequency = fields.Selection(
        [
            ('monthly', 'Monthly'),
            ('bimonthly', 'Bi-Monthly'),
            ('quarterly', 'Quarterly')
        ],
        string="Cleaning Frequency"
    )

    custom_illumination = fields.Boolean(string="Illumination")

    illumination_frequency = fields.Selection(
        [
            ('monthly', 'Monthly'),
            ('bimonthly', 'Bi-Monthly'),
            ('quarterly', 'Quarterly')
        ],
        string="Illumination Frequency"
    )

    @api.depends('task_ids')
    def _compute_task_count(self):
        for rec in self:
            rec.task_count = len(rec.task_ids)

    def action_view_tasks(self):
        return {
            'name': 'Tasks',
            'type': 'ir.actions.act_window',
            'res_model': 'project.task',
            'view_mode': 'list,form',
            'domain': [('site_id', '=', self.id)],
            'context': {'default_site_id': self.id},
        }

    # @api.constrains('next_cleaning_task_date', 'next_illumination_task_date')
    # def _check_future_dates(self):
    #     today = fields.Date.today()
    #     for rec in self:
    #         if rec.next_cleaning_task_date and rec.next_cleaning_task_date < today:
    #             raise ValidationError("Next Cleaning Task Date cannot be in the past.")
    #         if rec.next_illumination_task_date and rec.next_illumination_task_date < today:
    #             raise ValidationError("Next Illumination Task Date cannot be in the past.")

    def _is_month_due(self, next_date):
        today = fields.Date.today()

        if not next_date:
            return False

        return (today.year, today.month) >= (next_date.year, next_date.month)

    def _get_month_range(self, date):
        start = date.replace(day=1)
        end = start + relativedelta(months=1, days=-1)
        return start, end

    def _get_next_month_date(self, current_date, frequency):
        base_date = (current_date or fields.Date.today()).replace(day=1)

        if frequency == 'monthly':
            return base_date + relativedelta(months=1)
        elif frequency == 'bimonthly':
            return base_date + relativedelta(months=2)
        elif frequency == 'quarterly':
            return base_date + relativedelta(months=3)

        return base_date



    @api.model
    def cron_create_site_tasks(self):
        sites = self.search([])
        Task = self.env['project.task']
        today = fields.Date.today()

        month_start, month_end = self._get_month_range(today)

        for site in sites:

            cleaning_due = (
                    site.custom_cleaning and
                    site.cleaning_frequency and
                    self._is_month_due(site.next_cleaning_task_date)
            )

            illumination_due = (
                    site.custom_illumination and
                    site.illumination_frequency and
                    self._is_month_due(site.next_illumination_task_date)
            )

            if not (cleaning_due or illumination_due):
                continue

            project = site.division_id.project_id if site.division_id else False
            comp = site.partner_id.company_id if site.partner_id else False

            if not project or not comp:
                continue

            existing_task = Task.search([
                ('site_id', '=', site.id),
                ('planned_date_begin', '=', month_start),
                ('is_auto_generated', '=', True),
            ], limit=1)

            if existing_task:
                continue

            print('creating')


            task_vals = {
                'company_id': comp.id,
                'partner_id': site.partner_id.id,
                'project_id': project.id,
                'name': site.name,
                'display_name': site.name,
                'site_id': site.id,
                'custom_area': site.area,
                'tax_id': site.tax_id,
                'planned_date_begin': month_start,
                'date_deadline': month_end,
                'is_auto_generated': True
            }

            if cleaning_due:
                task_vals.update({
                    'custom_cleaning': True,
                    'cleaning_frequency': site.cleaning_frequency,
                })

            if illumination_due:
                task_vals.update({
                    'custom_illumination': True,
                    'illumination_frequency': site.illumination_frequency,
                })

            print(task_vals)


            Task.create(task_vals)


            if cleaning_due:
                site.next_cleaning_task_date = self._get_next_month_date(
                    site.next_cleaning_task_date,
                    site.cleaning_frequency
                )

            if illumination_due:
                site.next_illumination_task_date = self._get_next_month_date(
                    site.next_illumination_task_date,
                    site.illumination_frequency
                )