from odoo import api, fields, models
from odoo.exceptions import ValidationError


class SaleOrderTasksWizard(models.TransientModel):
    _name = 'sale.order.tasks.wizard'
    _description = 'Fetch Tasks Wizard'

    sale_id = fields.Many2one('sale.order', string="Sale Order", readonly=True)
    team_id = fields.Many2one('project.custom.team', string="Team", required=True)
    date_start = fields.Datetime(string="Date Start", required=True)
    date_end = fields.Datetime(string="Date End", required=True)

    task_selection_ids = fields.Many2many('project.task', string="Select Tasks")

    task_line_ids = fields.One2many(
        'sale.order.tasks.wizard.line',
        'wizard_id',
        string="Tasks"
    )

    @api.constrains('date_start', 'date_end')
    def _check_date_range(self):
        for rec in self:
            if rec.date_end < rec.date_start:
                raise ValidationError("End Date must be greater than Start Date.")

    def action_select_all(self):
        # Select all rows
        self.task_line_ids.write({'selected': True})

        # Return the same wizard view to stay open
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }

    def action_unselect_all(self):
        self.task_line_ids.write({'selected': False})
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }


    def fetch_tasks_for_selection(self):
        self.ensure_one()

        project = self.sale_id.project_id
        if not project:
            raise ValidationError("Project must be set on the Sale Order.")

        # self.task_selection_ids = [(5, 0, 0)]

        tasks = self.env['project.task'].search([
            ('project_id', '=', project.id),
            ('custom_team_id', '=', self.team_id.id),
            ('custom_done_date', '>=', self.date_start),
            ('custom_done_date', '<=', self.date_end),
        ])

        if not tasks:
            raise ValidationError("No tasks found in the selected date range.")

        SaleOrder = self.env['sale.order']

        # Find other sale orders that already contain these tasks
        conflicting_sales = SaleOrder.search([
            ('id', '!=', self.sale_id.id),
            ('fetched_task_ids', 'in', tasks.ids),
            ('state', 'in', ['draft', 'sent', 'sale'])
        ])

        # Get conflicting task IDs
        conflicting_task_ids = set(conflicting_sales.mapped('fetched_task_ids').ids)

        # Remove conflicting tasks
        valid_tasks = tasks.filtered(lambda t: t.id not in conflicting_task_ids)

        if not valid_tasks:
            raise ValidationError("All tasks in this range are already used in other Sale Orders.")

        # print(conflicting_task_ids)
        # print(valid_tasks)

        self.task_line_ids = [(5, 0, 0)]

        lines = []
        for task in valid_tasks:
            lines.append((0, 0, {
                'task_id': task.id,
                'selected': False
            }))

        self.task_line_ids = lines

        # self.task_selection_ids = [(6, 0, valid_tasks.ids)]

        return {
            'name': 'Select Tasks to Fetch',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order.tasks.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('attock_petroleum.view_sale_order_tasks_wizard_form').id,
            'res_id': self.id,
            'target': 'new',
        }

    def confirm_selected_tasks(self):

        self.ensure_one()
        self.sale_id.write({'fetched_task_ids': [(5, 0, 0)]})
        self.sale_id.write({'order_line': [(5, 0, 0)]})

        selected_tasks = self.task_line_ids.filtered(lambda l: l.selected).mapped('task_id')
        if not selected_tasks:
            raise ValidationError("No tasks selected!")

        has_cleaning = any(t.custom_cleaning for t in selected_tasks)
        has_illumination = any(t.custom_illumination for t in selected_tasks)

        cleaning_product = self.env['product.product'].search([('is_cleaning', '=', True)], limit=1)
        illumination_product = self.env['product.product'].search([('is_illumination', '=', True)], limit=1)

        if has_cleaning and not cleaning_product:
            raise ValidationError("No product found for cleaning.")

        if has_illumination and not illumination_product:
            raise ValidationError("No product found for illumination.")



        self.sale_id.fetched_task_ids = [(6, 0, selected_tasks.ids)]
        self.sale_id.project_team = self.team_id




        # self.sale_id.fetched_task_ids = [(6, 0, selected_tasks.ids)]
        self.sale_id._compute_tasks_ids()

        # Count cleaning / illumination
        # cleaning_count = len(selected_tasks.filtered(lambda t: t.custom_cleaning))
        # illumination_count = len(selected_tasks.filtered(lambda t: t.custom_illumination))



        tax_group_map = {}

        for task in selected_tasks:
            tax = task.site_id.tax_id if task.site_id and task.site_id.tax_id else False
            tax_key = tax.id if tax else False

            if tax_key not in tax_group_map:
                tax_group_map[tax_key] = {
                    'tax': tax,
                    'cleaning': 0,
                    'illumination': 0,
                }

            if task.custom_cleaning:
                tax_group_map[tax_key]['cleaning'] += 1

            if task.custom_illumination:
                tax_group_map[tax_key]['illumination'] += 1

        order = self.sale_id

        for tax_key, values in tax_group_map.items():
            tax = values['tax']
            cleaning_count = values['cleaning']
            illumination_count = values['illumination']

            tax_command = [(6, 0, [tax.id])] if tax else False

            # 🔹 Cleaning
            if cleaning_product and cleaning_count:
                line = order.order_line.filtered(
                    lambda l: l.product_id.id == cleaning_product.id
                              and set(l.tax_ids.ids) == set([tax.id] if tax else [])
                )

                if line:
                    line.product_uom_qty += cleaning_count
                else:
                    self.env['sale.order.line'].create({
                        'order_id': order.id,
                        'product_id': cleaning_product.id,
                        'name': cleaning_product.name,
                        'product_uom_qty': cleaning_count,
                        'price_unit': cleaning_product.lst_price,
                        'tax_ids': tax_command,
                    })

            # 🔹 Illumination
            if illumination_product and illumination_count:
                line = order.order_line.filtered(
                    lambda l: l.product_id.id == illumination_product.id
                              and set(l.tax_ids.ids) == set([tax.id] if tax else [])
                )

                if line:
                    line.product_uom_qty += illumination_count
                else:
                    self.env['sale.order.line'].create({
                        'order_id': order.id,
                        'product_id': illumination_product.id,
                        'name': illumination_product.name,
                        'product_uom_qty': illumination_count,
                        'price_unit': illumination_product.lst_price,
                        'tax_ids': tax_command,
                    })

        # print("\n===== SELECTED TASKS =====")
        # for t in selected_tasks:
        #     print(
        #         f"Task: {t.id} | Site: {t.site_id.id} | Tax: {t.site_id.tax_id.id if t.site_id and t.site_id.tax_id else None} | Cleaning: {t.custom_cleaning} | Illumination: {t.custom_illumination}")
        # print("===== END =====\n")
        #
        # print("\n===== TAX GROUP MAP =====")
        # for k, v in tax_group_map.items():
        #     print(f"Tax ID: {k}")
        #     print(f"  Cleaning: {v['cleaning']}")
        #     print(f"  Illumination: {v['illumination']}")
        #     print(f"  Tax Record: {v['tax']}")
        # print("===== END =====\n")



        # order = self.sale_id
        # division = self.env['customer.division'].search([('project_id', '=', order.project_id.id)], limit=1)
        # tax_command = [(6, 0, [division.tax_id.id])] if division and division.tax_id else False
        #
        # # Create / update cleaning line
        # if cleaning_product and cleaning_count:
        #     line = order.order_line.filtered(lambda l: l.product_id.id == cleaning_product.id)
        #     if line:
        #         line.product_uom_qty = cleaning_count
        #     else:
        #         self.env['sale.order.line'].create({
        #             'order_id': order.id,
        #             'product_id': cleaning_product.id,
        #             'name': cleaning_product.name,
        #             'product_uom_qty': cleaning_count,
        #             'price_unit': cleaning_product.lst_price,
        #             'tax_ids': tax_command,
        #         })
        #
        # # Create / update illumination line
        # if illumination_product and illumination_count:
        #     line = order.order_line.filtered(lambda l: l.product_id.id == illumination_product.id)
        #     if line:
        #         line.product_uom_qty = illumination_count
        #     else:
        #         self.env['sale.order.line'].create({
        #             'order_id': order.id,
        #             'product_id': illumination_product.id,
        #             'name': illumination_product.name,
        #             'product_uom_qty': illumination_count,
        #             'price_unit': illumination_product.lst_price,
        #             'tax_ids': tax_command,
        #         })

        added_count = len(selected_tasks)

        message = f"{added_count} task(s) added.\n"

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Task Fetch Result',
                'message': message,
                'type': 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }



class SaleOrderTasksWizardLine(models.TransientModel):
    _name = 'sale.order.tasks.wizard.line'
    _description = 'Task Selection Line'

    wizard_id = fields.Many2one('sale.order.tasks.wizard')
    task_id = fields.Many2one('project.task', string="Task")
    selected = fields.Boolean(string="Select")

    name = fields.Char(related="task_id.name")
    custom_done_date = fields.Datetime(related="task_id.custom_done_date")
    custom_cleaning = fields.Boolean(related="task_id.custom_cleaning")
    custom_illumination = fields.Boolean(related="task_id.custom_illumination")

    def action_process_selected(self):
        # selected rows from one2many
        selected_lines = self.task_line_ids.filtered(lambda l: l._origin in self.env.context.get('selected_ids', []))