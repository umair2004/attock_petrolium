from email.policy import default

from odoo import models, fields, api
from datetime import datetime, date
from odoo.exceptions import ValidationError
import calendar
from odoo.tools import html2plaintext



class SummaryReportWizard(models.TransientModel):
    _name = 'summary.report.wizard'
    _description = 'Summary Report Wizard'

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )

    year = fields.Integer(
        string="Year",
        default=lambda self: datetime.now().year,
        required=True
    )

    month_ids = fields.Many2many(
        'summary.report.month',
        string="Months",
        required=True
    )

    partner_id = fields.Many2one(
        'res.partner',
        string="Customer",
        domain="[('customer_rank','>',0)]"
    )

    region_ids = fields.Many2many(
        'customer.division',
        string="Regions",
        domain="[('partner_id','=',partner_id)]"
    )

    site_ids = fields.Many2many(
        'customer.site',
        string="Sites",
        domain="[('division_id','in',region_ids)]"
    )

    project_team = fields.Many2many('project.custom.team', string="Team")

    subject = fields.Char(
        string="Subject",
        default="Cleaning & Preventive Maintenance of Signage Illumination & Misc. Services - APL Filling Stations"
    )

    # company_person_id = fields.Many2one(
    #     'res.partner',
    #     string="Customer Person",
    #     domain="[('parent_id','=',partner_id)]"
    # )



    # region_id = fields.Many2one(
    #     'customer.division',
    #     string="Regions",
    #     domain="[('partner_id','=',partner_id)]"
    # )
    # site_id = fields.Many2one(
    #     'customer.site',
    #     string="Sites",
    #     domain="[('division_id','in',region_id)]"
    # )
    company_person = fields.Char(
        string="Customer Person",
        default='Mr. Shahid Butt'
    )

    doc_num = fields.Char(
        string="Document Number",
        default='ALMA/FC/1218'
    )

    # date_from = fields.Date(string="Date From", required=1)
    # date_to = fields.Date(string="Date To", readonly=True)



    @api.onchange('region_ids')
    def _onchange_region_ids(self):
        self.site_ids = False

    @api.onchange('partner_id')
    def _onchange_region_ids(self):
        self.region_ids = False
        self.site_ids = False





    def _get_all_data(self):
        self.ensure_one()
        comp = self.company_id
        customer = self.partner_id if self.partner_id else None
        # sites = self.site_ids if self.site_ids else None
        regions = self.region_ids if self.region_ids else None
        customer_person = self.company_person if self.company_person else None
        subject = self.subject or None
        team = self.project_team or None


        logo_data = False
        if comp.logo:
            logo_data = f"data:image/png;base64,{comp.logo.decode() if isinstance(comp.logo, bytes) else comp.logo}"

        month_numbers = self.month_ids.mapped('number')


        invoice_domain = [
            ('company_id', '=', comp.id),
            ('state', '=', 'posted'),
            ('move_type', '=', 'out_invoice'),
            ('invoice_date', '!=', False),
        ]

        if customer:
            invoice_domain += [('partner_id', '=', customer.id)]

        if team:
            invoice_domain += [('project_team', 'in', team.ids)]

        all_project_ids = set()

        if regions:
            all_project_ids.update(region.project_id.id for region in regions if region.project_id)

        all_project_ids = list(all_project_ids)
        # print(all_project_ids)

        if all_project_ids:
            invoice_domain += [('project_id', 'in', all_project_ids)]

        # if sites:
        #     invoice_domain += [('site_id', 'in', sites.ids)]

        month_conditions = []

        for month in month_numbers:
            last_day = calendar.monthrange(self.year, month)[1]

            start = f"{self.year}-{month:02d}-01"
            end = f"{self.year}-{month:02d}-{last_day}"

            month_conditions.append([
                '&',
                ('invoice_date', '>=', start),
                ('invoice_date', '<=', end)
            ])

        if month_conditions:
            domain_month = month_conditions[0]
            for cond in month_conditions[1:]:
                domain_month = ['|'] + domain_month + cond

            invoice_domain += domain_month

        invoices = self.env['account.move'].search(invoice_domain, order='invoice_date asc')
        total_inv = len(invoices)

        # for inv in invoices:
        #
        #     print(inv.project_id)

        invoice_list = []
        total_amount = 0
        total_tax = 0
        total_total = 0
        team_grouped_invoices = {}
        for inv in invoices:

            invoice_lines_data = []
            inv_tax_rate = 0

            if inv.invoice_line_ids and inv.invoice_line_ids[0].tax_ids:
                inv_tax_rate = inv.invoice_line_ids[0].tax_ids[0].name

            print(inv_tax_rate)

            for line in inv.invoice_line_ids:
                if not line.product_id:
                    continue

                # tax_rates = ", ".join([f"{t.amount}%" for t in line.tax_ids]) or "0%"

                invoice_lines_data.append({
                    'product_name': line.product_id.name,
                    'qty': line.quantity,
                    'rate': line.price_unit,
                    'amount': line.price_subtotal,
                    'amount_total': line.price_total,
                    # 'tax_rate': tax_rates,
                })


            total_tax += inv.amount_tax
            total_total += inv.amount_total
            total_amount += inv.amount_untaxed

            inv_date_str = ""
            if inv.invoice_date:
                if isinstance(inv.invoice_date, str):
                    date_obj = datetime.strptime(inv.invoice_date, '%Y-%m-%d')
                else:
                    date_obj = inv.invoice_date
                inv_date_str = date_obj.strftime('%B %Y')
                inv_date_format = date_obj.strftime('%b %d, %Y')


            if inv.project_team:
                for team in inv.project_team:
                    team_grouped_invoices.setdefault(team, []).append({
                        'name': inv.name,
                        'vat': inv.partner_id.vat,
                        'strn': inv.partner_id.strn,
                        'inv_date': inv.invoice_date,
                        'inv_date_str': inv_date_str,
                        'inv_date_format': inv_date_format,
                        'regions': ", ".join(inv.project_id.region_ids.mapped('name')) if inv.project_id else "",
                        'is_cleaning_illumination': inv.is_cleaning_illumination,
                        'amount_in_words': inv.currency_id.amount_to_text(inv.amount_total),
                        'amount_total': inv.amount_total,
                        'amount_tax': inv.amount_tax,
                        'currency': inv.currency_id.name,
                        'lines': invoice_lines_data,
                        'inv_tax_rate': inv_tax_rate,
                    })
            else:
                # Invoices with no team
                team_grouped_invoices.setdefault(None, []).append({
                    'name': inv.name,
                    'vat': inv.partner_id.vat,
                    'strn': inv.partner_id.strn,
                    'inv_date': inv.invoice_date,
                    'inv_date_str': inv_date_str,
                    'inv_date_format': inv_date_format,
                    'regions': ", ".join(inv.project_id.region_ids.mapped('name')) if inv.project_id else "",
                    'is_cleaning_illumination': inv.is_cleaning_illumination,
                    'amount_in_words': inv.currency_id.amount_to_text(inv.amount_total),
                    'amount_total': inv.amount_total,
                    'amount_tax': inv.amount_tax,
                    'currency': inv.currency_id.name,
                    'lines': invoice_lines_data,
                    'inv_tax_rate': inv_tax_rate,
                })

        # Step 2: Sort teams by sequence (None goes last)
        sorted_teams = sorted(
            team_grouped_invoices.keys(),
            key=lambda t: t.sequence if t else float('inf')
        )

        # Step 3: Build final grouped list with team-wise Excel-style letters
        grouped_invoice_list = []
        for team in sorted_teams:
            invoices_for_team = team_grouped_invoices[team]

            # Assign letter_index per team
            for idx, inv in enumerate(invoices_for_team):
                inv['letter_index'] = get_excel_style(idx)

            # Add rowspan (number of invoices) for merged team column in QWeb
            team_rowspan = len(invoices_for_team)

            grouped_invoice_list.append({
                'team_name': team.name if team else 'No Team',
                'invoices': invoices_for_team,
                'rowspan': team_rowspan,
            })

        return {
            'company_report_footer': comp.report_footer,
            'comp_name': comp.name,
            'comp_vat': comp.vat,
            'comp_strn': comp.strn,
            'doc_num': self.doc_num,
            'cust': customer.name,
            'cust_street': customer.street,
            'cust_street2': customer.street2,
            'cust_state': customer.state_id.name,
            'cust_city': customer.city,
            'cust_country_id_name': customer.country_id.name,
            'cust_per': customer_person,
            'subject': subject,
            'comp_id': comp.id,
            'comp_logo': logo_data,
            'grouped_invoice_list': grouped_invoice_list,
            'total_tax': total_tax,
            'total_total': total_total,
            'total_amount': total_amount,
            'total_inv': total_inv,
            # 'invoices': invoice_list,

        }

    def action_generate_report(self):
        self.ensure_one()
        if not self.partner_id:
            raise ValidationError("Please select a Customer before generating the report.")

        data = self._get_all_data()


        return self.env.ref('attock_petroleum.summary_report_qweb').with_context(
            company=self.company_id.id
        ).report_action(self, data=data, config=False)





class InvoiceReportWizard(models.TransientModel):
    _name = 'invoice.report.wizard'
    _description = 'Invoice Report Wizard'

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )

    year = fields.Integer(
        string="Year",
        default=lambda self: datetime.now().year,
        required=True
    )

    month_ids = fields.Many2many(
        'summary.report.month',
        string="Months",
        required=True
    )

    partner_id = fields.Many2one(
        'res.partner',
        string="Customer",
        domain="[('customer_rank','>',0)]"
    )

    region_ids = fields.Many2many(
        'customer.division',
        string="Regions",
        domain="[('partner_id','=',partner_id)]"
    )

    site_ids = fields.Many2many(
        'customer.site',
        string="Sites",
        domain="[('division_id','in',region_ids)]"
    )

    project_team = fields.Many2many('project.custom.team', string="Team")

    subject = fields.Char(
        string="Subject",
        default="Cleaning & Preventive Maintenance of Signage Illumination & Misc. Services - APL Filling Stations"
    )

    tax_ids = fields.Many2many(
        'account.tax',
        string='Taxes',
        domain=[('type_tax_use', '=', 'sale')],
    )

    # company_person_id = fields.Many2one(
    #     'res.partner',
    #     string="Customer Person",
    #     domain="[('parent_id','=',partner_id)]"
    # )



    # region_id = fields.Many2one(
    #     'customer.division',
    #     string="Regions",
    #     domain="[('partner_id','=',partner_id)]"
    # )
    # site_id = fields.Many2one(
    #     'customer.site',
    #     string="Sites",
    #     domain="[('division_id','in',region_id)]"
    # )
    company_person = fields.Char(
        string="Customer Person",
        default='Mr. Shahid Butt'
    )

    doc_num = fields.Char(
        string="Document Number",
        default='ALMA/FC/1218'
    )

    # date_from = fields.Date(string="Date From", required=1)
    # date_to = fields.Date(string="Date To", readonly=True)



    @api.onchange('region_ids')
    def _onchange_region_ids(self):
        self.site_ids = False

    @api.onchange('partner_id')
    def _onchange_region_ids(self):
        self.region_ids = False
        self.site_ids = False





    def _get_all_data(self):
        self.ensure_one()
        comp = self.company_id
        customer = self.partner_id if self.partner_id else None
        selected_tax_ids = self.tax_ids.ids if self.tax_ids else []
        # sites = self.site_ids if self.site_ids else None
        regions = self.region_ids if self.region_ids else None
        customer_person = self.company_person if self.company_person else None
        subject = self.subject or None
        team = self.project_team or None


        logo_data = False
        if comp.logo:
            logo_data = f"data:image/png;base64,{comp.logo.decode() if isinstance(comp.logo, bytes) else comp.logo}"

        month_numbers = self.month_ids.mapped('number')


        invoice_domain = [
            ('company_id', '=', comp.id),
            ('state', '=', 'posted'),
            ('move_type', '=', 'out_invoice'),
            ('invoice_date', '!=', False),
        ]

        if customer:
            invoice_domain += [('partner_id', '=', customer.id)]

        if team:
            invoice_domain += [('project_team', 'in', team.ids)]

        all_project_ids = set()

        if regions:
            all_project_ids.update(region.project_id.id for region in regions if region.project_id)

        all_project_ids = list(all_project_ids)
        # print(all_project_ids)

        if all_project_ids:
            invoice_domain += [('project_id', 'in', all_project_ids)]

        # if sites:
        #     invoice_domain += [('site_id', 'in', sites.ids)]

        month_conditions = []

        for month in month_numbers:
            last_day = calendar.monthrange(self.year, month)[1]

            start = f"{self.year}-{month:02d}-01"
            end = f"{self.year}-{month:02d}-{last_day}"

            month_conditions.append([
                '&',
                ('invoice_date', '>=', start),
                ('invoice_date', '<=', end)
            ])

        if month_conditions:
            domain_month = month_conditions[0]
            for cond in month_conditions[1:]:
                domain_month = ['|'] + domain_month + cond

            invoice_domain += domain_month

        invoices = self.env['account.move'].search(invoice_domain, order='invoice_date asc')
        total_inv = len(invoices)
        # for inv in invoices:
        #
        #     print(inv.project_id)

        invoice_list = []
        total_amount = 0
        total_tax = 0
        total_total = 0
        team_grouped_invoices = {}
        for inv in invoices:

            invoice_lines_data = []
            inv_tax_rate = False
            first_tax_id = False
            first_tax_description = False

            for line in inv.invoice_line_ids:
                if line.tax_ids:
                    first_tax_id = line.tax_ids[0].id
                    first_tax_description = line.tax_ids[0].description
                    first_tax_description = html2plaintext(first_tax_description or '').upper()
                    inv_tax_rate = line.tax_ids[0].name
                    break

            if selected_tax_ids and first_tax_id not in selected_tax_ids:
                continue


            for line in inv.invoice_line_ids:


                if not line.product_id:
                    continue


                invoice_lines_data.append({
                    'product_name': line.product_id.name,
                    'qty': line.quantity,
                    'rate': line.price_unit,
                    'amount': line.price_subtotal,
                    'amount_total': line.price_total,
                })


            total_tax += inv.amount_tax
            total_total += inv.amount_total
            total_amount += inv.amount_untaxed

            inv_date_str = ""
            if inv.invoice_date:
                if isinstance(inv.invoice_date, str):
                    date_obj = datetime.strptime(inv.invoice_date, '%Y-%m-%d')
                else:
                    date_obj = inv.invoice_date
                inv_date_str = date_obj.strftime('%B %Y')
                inv_date_format = date_obj.strftime('%b %d, %Y')


            if inv.project_team:
                for team in inv.project_team:
                    team_grouped_invoices.setdefault(team, []).append({
                        'name': inv.name,
                        'vat': inv.partner_id.vat,
                        'strn': inv.partner_id.strn,
                        'inv_date': inv.invoice_date,
                        'inv_date_str': inv_date_str,
                        'inv_date_format': inv_date_format,
                        'regions': ", ".join(inv.project_id.region_ids.mapped('name')) if inv.project_id else "",
                        'is_cleaning_illumination': inv.is_cleaning_illumination,
                        'amount_in_words': inv.currency_id.amount_to_text(inv.amount_total),
                        'amount_total': inv.amount_total,
                        'amount_tax': inv.amount_tax,
                        'currency': inv.currency_id.name,
                        'lines': invoice_lines_data,
                        'inv_tax_rate': inv_tax_rate,
                        'first_tax_description': first_tax_description,
                    })
            else:
                # Invoices with no team
                team_grouped_invoices.setdefault(None, []).append({
                    'name': inv.name,
                    'vat': inv.partner_id.vat,
                    'strn': inv.partner_id.strn,
                    'inv_date': inv.invoice_date,
                    'inv_date_str': inv_date_str,
                    'inv_date_format': inv_date_format,
                    'regions': ", ".join(inv.project_id.region_ids.mapped('name')) if inv.project_id else "",
                    'is_cleaning_illumination': inv.is_cleaning_illumination,
                    'amount_in_words': inv.currency_id.amount_to_text(inv.amount_total),
                    'amount_total': inv.amount_total,
                    'amount_tax': inv.amount_tax,
                    'currency': inv.currency_id.name,
                    'lines': invoice_lines_data,
                    'inv_tax_rate': inv_tax_rate,
                    'first_tax_description': first_tax_description,
                })

        # Step 2: Sort teams by sequence (None goes last)
        sorted_teams = sorted(
            team_grouped_invoices.keys(),
            key=lambda t: t.sequence if t else float('inf')
        )

        # Step 3: Build final grouped list with team-wise Excel-style letters
        grouped_invoice_list = []
        for team in sorted_teams:
            invoices_for_team = team_grouped_invoices[team]

            # Assign letter_index per team
            for idx, inv in enumerate(invoices_for_team):
                inv['letter_index'] = get_excel_style(idx)

            # Add rowspan (number of invoices) for merged team column in QWeb
            team_rowspan = len(invoices_for_team)

            grouped_invoice_list.append({
                'team_name': team.name if team else 'No Team',
                'invoices': invoices_for_team,
                'rowspan': team_rowspan,
            })

        return {
            'company_report_footer': comp.report_footer,
            'comp_name': comp.name,
            'comp_vat': comp.vat,
            'comp_strn': comp.strn,
            'doc_num': self.doc_num,
            'cust': customer.name,
            'cust_street': customer.street,
            'cust_street2': customer.street2,
            'cust_state': customer.state_id.name,
            'cust_city': customer.city,
            'cust_country_id_name': customer.country_id.name,
            'cust_per': customer_person,
            'subject': subject,
            'comp_id': comp.id,
            'comp_logo': logo_data,
            'grouped_invoice_list': grouped_invoice_list,
            'total_tax': total_tax,
            'total_total': total_total,
            'total_amount': total_amount,
            'total_inv': total_inv,
            # 'invoices': invoice_list,

        }

        # invoices = self.env['account.move'].search(invoice_domain, order='invoice_date asc')
        # total_inv = len(invoices)
        #
        # total_amount = 0
        # total_tax = 0
        # total_total = 0
        #
        # # ✅ TAX → LINES
        # tax_grouped_lines = {}
        #
        # for inv in invoices:
        #
        #     total_tax += inv.amount_tax
        #     total_total += inv.amount_total
        #     total_amount += inv.amount_untaxed
        #
        #     # Date formatting
        #     inv_date_str = ""
        #     inv_date_format = ""
        #
        #     if inv.invoice_date:
        #         if isinstance(inv.invoice_date, str):
        #             date_obj = datetime.strptime(inv.invoice_date, '%Y-%m-%d')
        #         else:
        #             date_obj = inv.invoice_date
        #
        #         inv_date_str = date_obj.strftime('%B %Y')
        #         inv_date_format = date_obj.strftime('%b %d, %Y')
        #
        #     for line in inv.invoice_line_ids:
        #
        #         if not line.product_id:
        #             continue
        #
        #         taxes = line.tax_ids if line.tax_ids else []
        #         if not taxes:
        #             taxes = [False]
        #
        #         for tax in taxes:
        #             tax_name = tax.name if tax else "No Tax"
        #
        #             tax_grouped_lines.setdefault(tax_name, [])
        #
        #             tax_grouped_lines[tax_name].append({
        #                 'invoice_name': inv.name,
        #                 'inv_date_format': inv_date_format,
        #                 'product_name': line.product_id.name,
        #                 'qty': line.quantity,
        #                 'rate': line.price_unit,
        #                 'amount': line.price_subtotal,
        #                 'tax_amount': line.price_total - line.price_subtotal,
        #                 'currency': inv.currency_id.name,
        #             })
        #
        # # ============================================================
        # # ✅ FINAL STRUCTURE WITH TOTALS
        # # ============================================================
        #
        # grouped_invoice_list = []
        #
        # for tax_name, lines in tax_grouped_lines.items():
        #
        #     tax_subtotal = sum(l['amount'] for l in lines)
        #     tax_total = sum(l['tax_amount'] for l in lines)
        #
        #     for idx, l in enumerate(lines):
        #         l['sr'] = idx + 1
        #
        #     grouped_invoice_list.append({
        #         'tax_name': tax_name,
        #         'lines': lines,
        #         'subtotal': tax_subtotal,
        #         'tax_total': tax_total,
        #         'grand_total': tax_subtotal + tax_total,
        #     })
        #
        # # ============================================================
        # # ✅ RETURN
        # # ============================================================
        #
        # return {
        #     'grouped_invoice_list': grouped_invoice_list,
        #
        #     'total_tax': total_tax,
        #     'total_total': total_total,
        #     'total_amount': total_amount,
        #     'total_inv': total_inv,
        #
        #     'comp_name': comp.name,
        #     'comp_vat': comp.vat,
        #     'comp_strn': comp.strn,
        # }

    def action_generate_report(self):
        self.ensure_one()

        if not self.partner_id:
            raise ValidationError("Please select a Customer before generating the report.")

        data = self._get_all_data()


        return self.env.ref('attock_petroleum.invoice_report_qweb').with_context(
            company=self.company_id.id
        ).report_action(self, data=data, config=False)



def get_excel_style(index):
    """Convert 0 -> A, 25 -> Z, 26 -> AA, 27 -> AB, ..."""
    result = ""
    while index >= 0:
        result = chr(index % 26 + 65) + result
        index = index // 26 - 1
    return result

class SummaryReportMonth(models.Model):
    _name = 'summary.report.month'
    _description = 'Months'

    name = fields.Char(string="Month Name")
    number = fields.Integer(string="Month Number")


