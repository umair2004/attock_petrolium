from odoo import fields, models, api
import copy

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    fetched_task_ids = fields.Many2many('project.task', string="Fetched Tasks", readonly=True)
    project_id = fields.Many2one('project.project', domain=[('allow_billable', '=', True), ('is_template', '=', False)],
                                 copy=False,
                                 help="A task will be created for the project upon sales order confirmation. The analytic distribution of this project will also serve as a reference for newly created sales order items.")

    project_team = fields.Many2one('project.custom.team', string="Team", readonly=True)



    def write(self, vals):

        res = super().write(vals)

        for order in self:
            if order.tasks_ids and not order.project_team:
                first_task = order.tasks_ids[0]
                print(first_task)

                super(SaleOrder, order).write({
                    'project_team': first_task.custom_team_id.id
                })

        return res


    def _create_account_invoices(self, invoice_vals_list, final):
        """Split invoices by tax WITHOUT recursion."""
        all_invoices = self.env['account.move']

        for invoice_vals in invoice_vals_list:
            # Extract lines
            invoice_lines = invoice_vals.get('invoice_line_ids', [])

            tax_grouped_lines = {}

            for command, _, line_vals in invoice_lines:
                if command != 0:
                    continue

                tax_ids = tuple(sorted(line_vals.get('tax_ids', [(6, 0, [])])[0][2]))
                tax_grouped_lines.setdefault(tax_ids, []).append((0, 0, line_vals))

            # Create invoice per tax group
            for tax_ids, lines in tax_grouped_lines.items():
                new_invoice_vals = copy.deepcopy(invoice_vals)
                new_invoice_vals['invoice_line_ids'] = lines

                invoice = self.env['account.move'].sudo().with_context(
                    default_move_type='out_invoice'
                ).create(new_invoice_vals)

                all_invoices |= invoice

        return all_invoices


    def action_view_project_ids(self):
        self.ensure_one()

        action = super().action_view_project_ids()

        if action.get('res_model') == 'project.task':

            fetched_ids = self.fetched_task_ids.ids

            if fetched_ids:
                # Show both original tasks and fetched tasks
                action['domain'] = ['|',
                                    ('sale_order_id', '=', self.id),
                                    ('id', 'in', fetched_ids)
                                    ]
                # Remove the default search filter for sale_order_id (so fetched tasks appear)
                ctx = action.get('context', {})
                ctx.pop('search_default_sale_order_id', None)
                action['context'] = ctx
            else:
                # No fetched tasks: keep original filter for sale_order_id
                ctx = action.get('context', {})
                if 'search_default_sale_order_id' not in ctx:
                    ctx['search_default_sale_order_id'] = self.id
                action['context'] = ctx

        return action

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()

        if self.project_id:
            invoice_vals['project_id'] = self.project_id.id

        if self.project_team:
            invoice_vals['project_team'] = self.project_team.id

        if self.fetched_task_ids:
            all_task_ids = self.fetched_task_ids.ids
            invoice_vals['is_cleaning_illumination'] = True

        elif self.tasks_ids:
            all_task_ids = self.tasks_ids.ids

        else:
            all_task_ids = []

        all_task_ids = list(set(all_task_ids))

        if all_task_ids:
            invoice_vals['fetched_task_ids'] = [(6, 0, all_task_ids)]
        return invoice_vals



    @api.depends('order_line.product_id.project_id', 'fetched_task_ids')
    def _compute_tasks_ids(self):
        super()._compute_tasks_ids()

        for order in self:
            if order.fetched_task_ids:
                merged_tasks = order.tasks_ids | order.fetched_task_ids

                order.tasks_ids = merged_tasks
                order.tasks_count = len(merged_tasks)



