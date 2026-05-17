{
    'name': 'Attock Petroleum',

    'version':  '19.0.1.0.0',

    'depends': ['base', 'account', 'purchase_requisition', 'purchase_requisition_stock', 'project', 'industry_fsm', 'l10n_account_withholding_tax', 'sale', 'sale_project', 'maintenance', 'product', 'industry_fsm_stock', 'stock', 'stock_account'],

    'author': "MUFA",

    'category': "MUFA/Attock Petroleum",

    'data': [

        "security/ir.model.access.csv",


        "reports/external_layout_standard_inherit.xml",
        "reports/po_alternative_product_pdf.xml",
        "reports/monthlt_summary_report.xml",
        "reports/custom_sales_invoice_report.xml",
        "reports/aoc_sales_tax_invoice_report.xml",
        "reports/payment_receipt_voucher.xml",


        "wizards/compare_alternative_wizard.xml",
        "wizards/task_upload_wizard_view.xml",
        "wizards/inherit_payment_register.xml",
        "wizards/summary_report_wizard.xml",
        "wizards/change_services_wizard.xml",


        "data/cron_task_creation.xml",
        "data/done_task_action.xml",


        "views/inherit_purchase.xml",
        "views/inherit_product_category.xml",
        "views/inherit_account_move_mufa.xml",
        "views/inherit_project_task.xml",
        "views/inherit_sale_order.xml",
        "views/inherit_product.xml",
        "views/customer_division_view.xml",
        "views/customer_site_view.xml",
        "views/res_partner_view.xml",
        "views/inherit_maintenance_team.xml",
        "views/inherit_task_type.xml",
        "views/inherit_task_list_view.xml",
        "views/main_region_menu.xml",
        "views/inherit_res_company.xml",
        "views/inherit_maintenance_request.xml",
        "views/inherit_project_project.xml",
        "views/account_voucher_views.xml",
        # "views/inherit_maintenance_stage.xml",


    ],

    # 'assets': {
    #     'web.assets_backend': [
    #         'attock_petroleum/static/src/js/o2m_select_all.js',
    #     ],
    # },

}
