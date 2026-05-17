from odoo import models, fields, api, _
import base64
import io
import openpyxl
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError
from dateutil.relativedelta import relativedelta
from datetime import datetime
import calendar
import logging
_logger = logging.getLogger(__name__)

class ExcelSheet(models.TransientModel):
    _name = 'excel.sheet'
    _description = 'Excel Sheet Helper'

    name = fields.Char(string="Sheet Name", required=True)
    wizard_id = fields.Many2one('task.upload.wizard', string="Wizard")


class TaskUploadWizard(models.TransientModel):
    _name = 'task.upload.wizard'
    _description = 'Upload Tasks from Excel'

    project_id = fields.Many2one('project.project', required=1)

    file = fields.Binary('Excel File', required=True)
    file_name = fields.Char('File Name')

    sheet_id = fields.Many2one('excel.sheet', string="Sheet")
    sheet_line_ids = fields.One2many('excel.sheet', 'wizard_id', string="Sheets")

    date_start = fields.Datetime(string="Date Start")
    date_end = fields.Datetime(string="Date End")
    task_selection_ids = fields.Many2many('project.task', string="Select Tasks")

    customer_id = fields.Many2one(
        'res.partner',
        string="Customer",
        required = 1,
        help="Link the task to a customer"
    )




    @api.onchange('file')
    def _onchange_file(self):
        if not self.file:
            all_sheets = self.env['excel.sheet'].search([])
            if all_sheets:
                all_sheets.unlink()
            self.sheet_id = False
            return

        all_sheets = self.env['excel.sheet'].search([])
        if all_sheets:
            all_sheets.unlink()

        file_data = base64.b64decode(self.file)
        workbook = openpyxl.load_workbook(io.BytesIO(file_data))
        sheet_names = workbook.sheetnames

        sheets = self.env['excel.sheet']
        for name in sheet_names:
            sheet = sheets.create({'name': name})
            sheets |= sheet

        if sheets:
            self.sheet_id = sheets[0]




    # @api.onchange('file')
    # def _onchange_file(self):
    #     if not self.file:
    #         # Clear previous sheets for this wizard
    #         if self.sheet_line_ids:
    #             self.sheet_line_ids.unlink()
    #         self.sheet_id = False
    #         return
    #
    #     # Remove previous sheets of this wizard only
    #     if self.sheet_line_ids:
    #         self.sheet_line_ids.unlink()
    #
    #     # Decode the uploaded file safely
    #     try:
    #         file_data = base64.b64decode(self.file)
    #         workbook = openpyxl.load_workbook(io.BytesIO(file_data))
    #     except Exception:
    #         raise UserError("Invalid Excel file. Please select a valid .xlsx file.")
    #
    #     # all_sheets = self.env['excel.sheet'].search([])
    #     # if all_sheets:
    #     #     all_sheets.unlink()
    #
    #     # Create new sheet records linked to this wizard
    #     new_sheets = self.env['excel.sheet']
    #     for sheet_name in workbook.sheetnames:
    #         sheet = self.env['excel.sheet'].create({
    #             'name': sheet_name,
    #             'wizard_id': self.id
    #         })
    #         new_sheets |= sheet
    #
    #     # Assign first sheet as selected
    #     if new_sheets:
    #         self.sheet_id = new_sheets[0]
    #
    #     # Update One2many field so the view shows all sheets
    #     self.sheet_line_ids = [(6, 0, new_sheets.ids)]






    @api.onchange('project_id')
    def _onchange_project_id(self):
        if self.project_id and self.project_id.partner_id:
            self.customer_id = self.project_id.partner_id
        else:
            self.customer_id = False








    def action_upload_tasks(self):
        if not self.project_id:
            raise ValidationError("Project is not set.")

        if not self.customer_id:
            raise ValidationError("Customer is not set.")

        division = self.env['customer.division'].search([('project_id', '=', self.project_id.id)], limit=1)

        if not division:
            raise ValidationError("Region not found.")


        def is_true(value):
                if value is None:
                    return False
                return str(value).strip().lower() in ['yes', 'true', '1', 'y', 't']

        def get_cell_value(sheet, row, col):

            cell = sheet.cell(row, col)

            if cell.value:
                return cell.value

            for merged_range in sheet.merged_cells.ranges:

                if (merged_range.min_row <= row <= merged_range.max_row and
                        merged_range.min_col <= col <= merged_range.max_col):
                    return sheet.cell(merged_range.min_row, merged_range.min_col).value

            return None

        def build_headers(sheet, header_row, subheader_row):

            main_headers = []
            sub_headers = []

            for col in range(1, sheet.max_column + 1):
                main_headers.append(get_cell_value(sheet, header_row, col))
                sub_headers.append(get_cell_value(sheet, subheader_row, col))

            headers = []
            last_main = None

            for main, sub in zip(main_headers, sub_headers):

                if main:
                    main = main.strip().lower().replace(" ", "_")
                    last_main = main
                if sub:
                    sub = sub.strip().lower().replace(" ", "_")

                main = main or last_main

                if main and sub:
                    headers.append(f"{main}_{sub}")
                else:
                    headers.append(main or sub)
                # print('headers', headers)

            return headers

        def find_header_rows(sheet):

            header_row = None
            subheader_row = None

            for i in range(1, 20):

                row_values = [str(c.value).lower() if c.value else '' for c in sheet[i]]

                if any(x in row_values for x in ['monthly', 'bimonthly', 'quarterly']):
                    subheader_row = i
                    header_row = i - 1
                    break
            # print('header_row', header_row, 'subheader_row', subheader_row)

            return header_row, subheader_row



        if not self.file:
            raise UserError("Please upload an Excel file.")

        file_data = base64.b64decode(self.file)

        workbook = openpyxl.load_workbook(io.BytesIO(file_data))

        if self.sheet_id:
            sheet = workbook[self.sheet_id.name]
        else:
            sheet = workbook.active

        # fix merged cells
        # fill_merged_cells(sheet)

        # find header rows
        header_row, subheader_row = find_header_rows(sheet)

        if not header_row:
            raise UserError("Could not detect Excel headers.")

        headers = build_headers(sheet, header_row, subheader_row)

        # print(headers)

        tasks = []

        comp = self.env.company.id
        missing_sites = []

        if 'sites' not in headers:
            raise ValidationError("The column 'sites' is missing in the uploaded file.")

        def safe_date_parse(date_val):
            if not date_val:
                return False

            if isinstance(date_val, datetime):
                try:
                    swapped = datetime(
                        year=date_val.year,
                        month=date_val.day,
                        day=date_val.month,
                        hour=date_val.hour,
                        minute=date_val.minute,
                        second=date_val.second
                    )
                    return fields.Date.to_date(swapped)
                except ValueError:
                    return fields.Date.to_date(date_val)

            if isinstance(date_val, str):
                try:
                    return fields.Date.to_date(
                        datetime.strptime(date_val.strip(), '%d/%m/%Y')
                    )
                except (ValueError, TypeError):
                    return False

            return False



        def _get_next_date(base_date, frequency):
            if not base_date:
                return False

            base_date = base_date.replace(day=1)

            if frequency == 'monthly':
                return base_date + relativedelta(months=1)
            elif frequency == 'bimonthly':
                return base_date + relativedelta(months=2)
            elif frequency == 'quarterly':
                return base_date + relativedelta(months=3)

            return False

        for row in sheet.iter_rows(min_row=subheader_row + 1, values_only=True):
            values = dict(zip(headers, row))

            cleaning_frequency = False
            illumination_frequency = False

            # print('values.get(illumination_monthly)', values.get('Illumination_Monthly'))
            # print('values.get(illumination_bimonthly)', values.get('illumination_bimonthly'))
            # print('values.get(illumination_quarterly)', values.get('illumination_quarterly'))

            if is_true(values.get('cleaning_monthly')):
                cleaning_frequency = 'monthly'

            elif is_true(values.get('cleaning_bimonthly')):
                cleaning_frequency = 'bimonthly'

            elif is_true(values.get('cleaning_quarterly')):
                cleaning_frequency = 'quarterly'

            if is_true(values.get('illumination_monthly')):
                illumination_frequency = 'monthly'

            elif is_true(values.get('illumination_bimonthly')):
                illumination_frequency = 'bimonthly'

            elif is_true(values.get('illumination_quarterly')):
                illumination_frequency = 'quarterly'



            team_name = values.get('team')
            site_name = values.get('sites')
            tax = values.get('tax')


            # print('team_name', team_name)
            # print('tax', tax)
            # print(site_name, 'site_name')

            if not site_name:
                continue

            if team_name:
                team_name = team_name.strip()

            team_id = False
            if team_name:
                _logger.info('team_name', team_name)
                team = self.env['project.custom.team'].search([
                    ('active', '=', True),
                    ('name', '=', team_name)
                ], limit=1)
                if team:
                    team_id = team.id

            _logger.info('team_id', team_id)



            date_deadline = False
            planned_date_begin = values.get('date_start')
            # print(type(planned_date_begin))
            # planned_date_begin = safe_date_parse(planned_date_begin)
            # print(type(planned_date_begin))
            # print(planned_date_begin)
            if planned_date_begin:
                last_day = calendar.monthrange(planned_date_begin.year, planned_date_begin.month)[1]
                date_deadline = planned_date_begin.replace(day=last_day)
            # print(date_deadline)
            # continue
            _logger.info('planned_date_begin', planned_date_begin)
            _logger.info('date_deadline', date_deadline)




            if site_name:
                site_name = site_name.strip()
            site_id = False
            if division and site_name:
                site = self.env['customer.site'].search([
                    ('id', 'in', division.site_ids.ids),
                    ('name', '=', site_name)
                ], limit=1)

                site_vals = {
                    'custom_cleaning': bool(cleaning_frequency),
                    'custom_illumination': bool(illumination_frequency),
                    'cleaning_frequency': cleaning_frequency,
                    'illumination_frequency': illumination_frequency
                }

                if tax:
                    site_vals['tax_id'] = tax or False



                if cleaning_frequency:
                    site_vals['next_cleaning_task_date'] = _get_next_date(
                        planned_date_begin,
                        cleaning_frequency
                    )

                if illumination_frequency:
                    site_vals['next_illumination_task_date'] = _get_next_date(
                        planned_date_begin,
                        illumination_frequency
                    )

                if site:
                    site.write(site_vals)
                    site_id = site.id
                    # print(f'found "{site_name}"')
                else:
                    # print(f'not found "{site_name}"')
                    missing_sites.append(site_name)
                    continue



            vals = {
                'name': values.get('sites') or 'Imported Task',
                'site_id': site_id,
                'custom_team_id': team_id if team_id else None,
                'custom_area': values.get('area') or 'Imported Area',
                'project_id': self.project_id.id,
                'partner_id': self.customer_id.id,
                'company_id': comp,
                'user_ids': False,

                'planned_date_begin': planned_date_begin if planned_date_begin else False,
                'date_deadline': date_deadline if date_deadline else False,

                'custom_cleaning': bool(cleaning_frequency),
                'custom_illumination': bool(illumination_frequency),

                'cleaning_frequency': cleaning_frequency,
                'illumination_frequency': illumination_frequency,
            }

            print(vals)
            _logger.info(vals)

            self.env['project.task'].create(vals)
            # break

            # tasks.append(vals)

        # print(tasks)
        if missing_sites:
            message = "These sites were not found in this region:\n"
            message += "\n".join(f"{i + 1}. {site}" for i, site in enumerate(missing_sites))
        else:
            message = "All sites were found successfully."



        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': message,
                'type': 'warning' if missing_sites else 'success',
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }


