from odoo import http
from odoo.http import request
import io
import xlsxwriter

class PurchaseOrderXlsxController(http.Controller):

    @http.route('/purchase/order/xlsx/<int:po_id>', type='http', auth='user')
    def download_po_xlsx(self, po_id):
        po = request.env['purchase.order'].browse(po_id)

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        request.env['report.attock_petroleum.purchase_order_xlsx'] \
            .generate_xlsx_report(workbook, {}, po)

        workbook.close()
        output.seek(0)

        return request.make_response(
            output.read(),
            headers=[
                ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                ('Content-Disposition', 'attachment; filename=PO_Report.xlsx')
            ]
        )