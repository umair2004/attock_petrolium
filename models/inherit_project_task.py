from odoo import models, fields, api, _
import json
from dateutil.relativedelta import relativedelta
from datetime import timedelta
from odoo.exceptions import RedirectWarning


class ProjectProject(models.Model):
    _inherit = 'project.project'



    region_ids = fields.One2many(
        'customer.division',
        'project_id',
        string="Regions"
    )


class InheritProjectTask(models.Model):
    _inherit = 'project.task'

    date_overlap_warning_shown = fields.Boolean(
        string="Date Warning Shown",
        default=False,
        copy=False
    )

    next_cleaning_task_date = fields.Date(related="site_id.next_cleaning_task_date", store=True)
    next_illumination_task_date = fields.Date(related="site_id.next_illumination_task_date", store=True)



    before_done = fields.Boolean(
        related='stage_id.before_done',
        store=True
    )

    is_auto_generated = fields.Boolean(default=False)

    site_id = fields.Many2one(
        "customer.site",
        string="Site",
        required=1,
        ondelete='restrict'
    )

    tax_id = fields.Many2one(
        'account.tax',
        string="Default Tax",
        related="site_id.tax_id"
    )

    custom_creation_date = fields.Datetime(string="Creation Date")

    custom_done_date = fields.Datetime(string="Done Date")

    custom_area = fields.Char(string="Area", compute='_compute_area_from_site')
    custom_team_id = fields.Many2one(
        'project.custom.team',
        string='Team',
        ondelete='restrict'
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



    allowed_site_ids = fields.Many2many("customer.site", string="Allowed Sites", compute="_compute_allowed_sites",
                                        store=True)

    # name = fields.Char(string="Task Name", compute='_compute_area_from_site', store=True)
    name = fields.Char(related='site_id.name', store=True)
    display_name = fields.Char(string="Display Name", compute='_compute_area_from_site')


    def action_start(self):
        for task in self:
            stage = self.env['project.task.type'].search([
                ('before_done', '=', True),
                '|',
                ('project_ids', '=', False),
                ('project_ids', 'in', task.project_id.id)
            ], limit=1)

            if stage:
                task.write({
                    'stage_id': stage.id,
                    'state': '03_approved'
                })


    @api.depends('site_id')
    def _compute_area_from_site(self):
        for task in self:
            if task.site_id:
                task.custom_area = task.site_id.area
                task.name = task.site_id.name
                task.display_name = task.site_id.name
            else:
                task.custom_area = ""
                task.name = ""
                task.display_name = ""

   

    @api.depends('project_id')
    def _compute_allowed_sites(self):
        for task in self:
            if task.project_id:
                divisions = self.env['customer.division'].search([('project_id', '=', task.project_id.id)])
                sites = self.env['customer.site'].search([('division_id', 'in', divisions.ids)])
                task.allowed_site_ids = [(6, 0, sites.ids)]
                if task.site_id and task.site_id.id not in sites.ids:
                    task.site_id = False
            else:
                task.allowed_site_ids = False
                task.site_id = False





    def action_fsm_validate(self, stop_running_timers=False):
        # print('runnnnn')
        for task in self:
            # print(task.stage_id)
            if not task.custom_done_date:
                task.write({'custom_done_date': fields.Datetime.now()})

            done_stage = self.env['project.task.type'].search([
                ('is_done', '=', True),
                '|',
                ('project_ids', '=', False),
                ('project_ids', 'in', task.project_id.id)
            ], limit=1)

            if done_stage:
                task.write({
                    'stage_id': done_stage.id
                })

        return super(InheritProjectTask, self).action_fsm_validate(stop_running_timers=stop_running_timers)

    @api.onchange('stage_id')
    def _onchange_stage_id_done(self):
        if self.stage_id and self.stage_id.is_done:
            if self.state != '1_done':
                self.action_fsm_validate()


    def action_change_services(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Change Services',
            'res_model': 'change.services.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_task_id': self.id,
                'default_custom_cleaning': self.custom_cleaning,
                'default_cleaning_frequency': self.cleaning_frequency,
                'default_custom_illumination': self.custom_illumination,
                'default_illumination_frequency': self.illumination_frequency,
            }
        }



    @api.model_create_multi
    def create(self, vals_list):

        if self.env.context.get('skip_task_warning'):

            for vals in vals_list:
                vals['user_ids'] = [(5, 0, 0)]
                site_id = vals.get('site_id')
                if site_id:
                    site_record = self.env['customer.site'].browse(site_id)
                    if site_record.exists():
                        vals['name'] = site_record.name
                        vals['display_name'] = site_record.name
            return super().create(vals_list)

        for vals in vals_list:

            site_id = vals.get('site_id')
            planned_date_begin = vals.get('planned_date_begin')

            if site_id and planned_date_begin:
                check_date = fields.Datetime.to_datetime(planned_date_begin)

                existing = self.search([
                    ('site_id', '=', site_id),
                    ('planned_date_begin', '<=', check_date),
                    ('date_deadline', '>=', check_date),
                ])

                if existing:
                    existing.write({
                        'date_overlap_warning_shown': True,
                    })
                    for v in vals_list:
                        sid = v.get('site_id')
                        if sid:
                            site_rec = self.env['customer.site'].browse(sid)
                            if site_rec.exists():
                                v['name'] = site_rec.name
                                v['display_name'] = site_rec.name
                    raise RedirectWarning(
                        "A task for this site already exists in this period.",
                        self.env.ref('attock_petroleum.action_task_overlap_confirm').id,
                        "Create Anyway",
                        {
                            'vals_list': vals_list,
                            'model': self._name,
                            'is_create': True
                        }
                    )

        for vals in vals_list:
            vals['user_ids'] = [(5, 0, 0)]

            site_id = vals.get('site_id')
            if site_id:
                site_record = self.env['customer.site'].browse(site_id)
                if site_record.exists():
                    vals['name'] = site_record.name
                    vals['display_name'] = site_record.name

        return super().create(vals_list)



    def write(self, vals):

        if self.env.context.get('skip_task_warning'):
            return super().write(vals)

        for rec in self:

            if rec.date_overlap_warning_shown:
                # print('2')
                continue

            site_id = vals.get('site_id', rec.site_id.id)
            planned_date_begin = vals.get('planned_date_begin', rec.planned_date_begin)
            # print('3')
            # print(site_id, planned_date_begin)

            if site_id and planned_date_begin:


                check_date = fields.Datetime.to_datetime(planned_date_begin)

                # existing = self.search([
                #     ('id', '!=', rec.id),
                #     ('site_id', '=', site_id),
                #     ('planned_date_begin', '<=', check_date),
                #     ('date_deadline', '>=', check_date),
                # ], limit=1)

                domain = [
                    ('site_id', '=', site_id),
                    ('planned_date_begin', '<=', check_date),
                    ('date_deadline', '>=', check_date),
                ]

                # print(rec._origin.id)

                if rec._origin.id:
                    domain.append(('id', '!=', rec._origin.id))

                existing = self.search(domain)

                if existing:
                    existing.write({
                        'date_overlap_warning_shown': True,
                    })
                    # print(existing)
                    #
                    # print('raising')
                    # print(rec.id)

                    raise RedirectWarning(
                        "A task for this site already exists in this period.",
                        self.env.ref('attock_petroleum.action_task_overlap_confirm').id,
                        "Create Anyway",
                        {
                            'res_id': rec.id,
                            'vals': vals,
                            'model': self._name,
                            'is_create': False
                        }
                    )
        # print('ongoing')

        return super().write(vals)