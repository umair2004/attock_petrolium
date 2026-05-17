from odoo import models
import re


class PurchaseOrderXlsx(models.AbstractModel):
    _name = 'report.attock_petroleum.purchase_order_xlsx'

    def generate_xlsx_report(self, workbook, data, orders):
        sheet = workbook.add_worksheet('PO Comparison')

        header = workbook.add_format({'bold': True, 'border': 1})
        cell = workbook.add_format({'border': 1})
        bold_cell = workbook.add_format({'border': 1, 'bold': True})


        wizard = self.env['compare.alternative.print.wizard']
        report_data = wizard._prepare_compare_lines(orders[0])

        products = report_data['products']
        vendors = report_data['vendor_list']




        headers = ['Sr#', 'Item Description', 'UOM', 'Qty']
        for v in vendors:
            headers.append(v['currency'])
            headers.append(v['name'])
        sheet.write_row(0, 0, headers, header)


        row = 1
        sr = 1


        vendor_totals = {v['id']: 0.0 for v in vendors}

        for product in products.values():
            col = 0
            first_line = next(iter(product.values()))

            sheet.write(row, col, sr, cell); col += 1
            sheet.write(row, col, first_line['product_name'], cell); col += 1
            sheet.write(row, col, first_line['uom'], cell); col += 1
            sheet.write(row, col, first_line['qty'], cell); col += 1

            for vendor in vendors:
                line = product.get(vendor['id'])
                if line:
                    sheet.write(row, col, line['rate'], cell); col += 1
                    sheet.write(row, col, line['amount'], cell); col += 1
                    vendor_totals[vendor['id']] += line['amount']
                else:
                    sheet.write(row, col, '', cell); col += 1
                    sheet.write(row, col, '', cell); col += 1

            row += 1
            sr += 1


        ######### TOTALS ###########

        total_format = workbook.add_format({'bold': True, 'border': 1, 'align': 'right'})

        sheet.merge_range(row, 0, row, 3, 'Gross Total', total_format)

        col = 4
        for v in vendors:
            sheet.write(row, col, '', total_format)  # Rate column
            col += 1
            sheet.write(row, col, vendor_totals[v['id']], total_format)  # Amount column
            col += 1

        # Tax Row
        row += 1
        sheet.merge_range(row, 0, row, 3, 'Sales Tax', total_format)
        col = 4
        for v in vendors:
            sheet.write(row, col, '', total_format)
            col += 1
            sheet.write(row, col, v['tax_amount'], total_format)
            col += 1


        row += 1
        sheet.merge_range(row, 0, row, 3, 'Other Tax', total_format)
        col = 4
        for v in vendors:
            sheet.write(row, col, '', total_format)
            col += 1
            sheet.write(row, col, 0.0, total_format)
            col += 1



        # Net Total Row
        row += 1
        sheet.merge_range(row, 0, row, 3, 'Net Total', total_format)
        col = 4
        for v in vendors:
            sheet.write(row, col, '', total_format)
            col += 1
            net_total = vendor_totals[v['id']] + v['tax_amount']
            sheet.write(row, col, net_total, total_format)
            col += 1


