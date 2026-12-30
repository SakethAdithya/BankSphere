
from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape

from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from openpyxl import Workbook
from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment
)
from openpyxl.utils import get_column_letter

from .statement_services import (
    get_transaction_direction,
    get_transaction_summary,
    safe_csv_text
)


def generate_pdf_statement(customer, transactions):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()

    styles['Title'].textColor = colors.HexColor('#0b1f35')

    elements = []

    summary = get_transaction_summary(transactions)

    customer_name = (
        customer.user.get_full_name()
        or customer.user.username
    )

    elements.append(
        Paragraph('BankSphere', styles['Title'])
    )

    elements.append(
        Paragraph(
            'Bank Statement',
            styles['Heading2']
        )
    )

    elements.append(Spacer(1, 10))

    customer_details = [

        ['Customer Name', customer_name],

        ['Customer ID', customer.customer_id],

        ['Email', customer.user.email],

        [
            'Generated On',
            timezone.localtime(
                timezone.now()
            ).strftime('%d-%m-%Y %H:%M')
        ],

        ['Currency', 'INR'],

    ]

    customer_table = Table(
        customer_details,
        colWidths=[130, 350],
        hAlign='LEFT'
    )

    customer_table.setStyle(TableStyle([

        (
            'BACKGROUND',
            (0, 0),
            (0, -1),
            colors.HexColor('#e2e8f0')
        ),

        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),

        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),

        ('TOPPADDING', (0, 0), (-1, -1), 8),

        (
            'GRID',
            (0, 0),
            (-1, -1),
            0.5,
            colors.HexColor('#cbd5e1')
        ),

    ]))

    elements.append(customer_table)

    elements.append(Spacer(1, 20))

    summary_data = [

        [
            'Transactions',
            'Total Credits',
            'Total Debits',
            'Net Cash Flow'
        ],

        [
            str(summary['total_transactions']),

            f"INR {summary['total_credits']:,.2f}",

            f"INR {summary['total_debits']:,.2f}",

            f"INR {summary['net_cash_flow']:,.2f}"
        ]

    ]

    summary_table = Table(
        summary_data,
        colWidths=[180, 180, 180, 180]
    )

    summary_table.setStyle(TableStyle([

        (
            'BACKGROUND',
            (0, 0),
            (-1, 0),
            colors.HexColor('#059669')
        ),

        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),

        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),

        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),

        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),

        ('TOPPADDING', (0, 0), (-1, -1), 12),

        (
            'BACKGROUND',
            (0, 1),
            (-1, 1),
            colors.HexColor('#ecfdf5')
        ),

    ]))

    elements.append(summary_table)

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            'Transaction Details',
            styles['Heading2']
        )
    )

    table_data = [[

        'Date',
        'Account',
        'Description / Reference',
        'Credit (INR)',
        'Debit (INR)',
        'Balance (INR)',
        'Status'

    ]]

    for txn in transactions:

        direction = get_transaction_direction(txn)

        description = (
            escape(txn.get_transaction_type_display())
            + '<br/>'
            + escape(txn.description or '')
            + '<br/>Ref: '
            + escape(txn.reference_number or '')
        )

        table_data.append([

            timezone.localtime(
                txn.created_at
            ).strftime('%d-%m-%Y'),

            txn.account.account_number,

            Paragraph(
                description,
                styles['BodyText']
            ),

            (
                f'{txn.amount:,.2f}'
                if direction == 'credit'
                else '-'
            ),

            (
                f'{txn.amount:,.2f}'
                if direction == 'debit'
                else '-'
            ),

            f'{txn.balance_after:,.2f}',

            txn.get_status_display()

        ])

    if len(table_data) == 1:

        table_data.append([
            '-', '-', 'No transactions found',
            '-', '-', '-', '-'
        ])

    transaction_table = Table(
        table_data,
        repeatRows=1,
        colWidths=[
            70, 120, 220, 85, 85, 100, 75
        ]
    )

    transaction_table.setStyle(TableStyle([

        (
            'BACKGROUND',
            (0, 0),
            (-1, 0),
            colors.HexColor('#0b1f35')
        ),

        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),

        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),

        ('FONTSIZE', (0, 0), (-1, -1), 8),

        ('VALIGN', (0, 0), (-1, -1), 'TOP'),

        ('ALIGN', (3, 1), (5, -1), 'RIGHT'),

        ('BOTTOMPADDING', (0, 0), (-1, -1), 9),

        ('TOPPADDING', (0, 0), (-1, -1), 9),

        (
            'ROWBACKGROUNDS',
            (0, 1),
            (-1, -1),
            [
                colors.white,
                colors.HexColor('#f4f7fb')
            ]
        ),

        (
            'GRID',
            (0, 0),
            (-1, -1),
            0.3,
            colors.HexColor('#cbd5e1')
        ),

    ]))

    elements.append(transaction_table)

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            'Totals include completed transactions only. '
            'This is a filtered transaction report, not an '
            'official bank statement. Educational simulation only.',
            styles['Normal']
        )
    )

    def page_footer(canvas, doc):

        canvas.saveState()

        canvas.setFont('Helvetica', 8)

        canvas.setFillColor(
            colors.HexColor('#64748b')
        )

        canvas.drawString(
            25,
            15,
            'BankSphere - Educational Banking System'
        )

        canvas.drawRightString(
            landscape(A4)[0] - 25,
            15,
            f'Page {doc.page}'
        )

        canvas.restoreState()

    document.build(
        elements,
        onFirstPage=page_footer,
        onLaterPages=page_footer
    )

    buffer.seek(0)

    return buffer


def style_excel_header(sheet, row_number=1):

    for cell in sheet[row_number]:

        cell.fill = PatternFill(
            fill_type='solid',
            fgColor='0B1F35'
        )

        cell.font = Font(
            bold=True,
            color='FFFFFF'
        )

        cell.alignment = Alignment(
            horizontal='center',
            vertical='center',
            wrap_text=True
        )

    sheet.row_dimensions[row_number].height = 28


def generate_excel_statement(customer, transactions):

    workbook = Workbook()

    summary_sheet = workbook.active

    summary_sheet.title = 'Summary'

    summary = get_transaction_summary(transactions)

    summary_sheet.append([
        'BankSphere Statement',
        'Details'
    ])

    summary_sheet.append([
        'Customer Name',
        safe_csv_text(
            customer.user.get_full_name()
            or customer.user.username
        )
    ])

    summary_sheet.append([
        'Customer ID',
        safe_csv_text(customer.customer_id)
    ])

    summary_sheet.append([
        'Email',
        safe_csv_text(customer.user.email)
    ])

    summary_sheet.append([
        'Generated On',
        timezone.localtime(
            timezone.now()
        ).strftime('%d-%m-%Y %H:%M')
    ])

    summary_sheet.append([
        'Total Transactions',
        summary['total_transactions']
    ])

    summary_sheet.append([
        'Total Credits',
        summary['total_credits']
    ])

    summary_sheet.append([
        'Total Debits',
        summary['total_debits']
    ])

    summary_sheet.append([
        'Net Cash Flow',
        summary['net_cash_flow']
    ])

    summary_sheet.append([
        'Currency',
        'INR'
    ])

    summary_sheet.append([
        'Report Type',
        'Educational simulation - filtered transactions'
    ])

    style_excel_header(summary_sheet)

    summary_sheet.column_dimensions['A'].width = 30
    summary_sheet.column_dimensions['B'].width = 60

    for row in range(7, 10):

        summary_sheet.cell(
            row=row,
            column=2
        ).number_format = '#,##0.00'

    sheet = workbook.create_sheet('Transactions')

    sheet.append([

        'Transaction ID',

        'Date and Time',

        'Account Number',

        'Transaction Type',

        'Description',

        'Reference Number',

        'From Account',

        'To Account',

        'Amount (INR)',

        'Credit (INR)',

        'Debit (INR)',

        'Balance After (INR)',

        'Status'

    ])

    for txn in transactions:

        direction = get_transaction_direction(txn)

        credit = (
            txn.amount
            if direction == 'credit'
            else Decimal('0.00')
        )

        debit = (
            txn.amount
            if direction == 'debit'
            else Decimal('0.00')
        )

        sheet.append([

            safe_csv_text(txn.transaction_id),

            timezone.localtime(
                txn.created_at
            ).replace(tzinfo=None),

            safe_csv_text(
                txn.account.account_number
            ),

            safe_csv_text(
                txn.get_transaction_type_display()
            ),

            safe_csv_text(txn.description),

            safe_csv_text(txn.reference_number),

            safe_csv_text(txn.from_account),

            safe_csv_text(txn.to_account),

            txn.amount,

            credit,

            debit,

            txn.balance_after,

            safe_csv_text(
                txn.get_status_display()
            )

        ])

    style_excel_header(sheet)

    widths = [
        40, 24, 24, 24, 55, 40, 24,
        24, 20, 20, 20, 22, 18
    ]

    for index, width in enumerate(widths, start=1):

        sheet.column_dimensions[
            get_column_letter(index)
        ].width = width

    for row in sheet.iter_rows(min_row=2):

        row[1].number_format = 'DD-MM-YYYY HH:MM:SS'

        for cell in row[8:12]:

            cell.number_format = '#,##0.00'

        row[9].font = Font(color='059669')

        row[10].font = Font(color='DC2626')

        if row[0].row % 2 == 0:

            for cell in row:

                cell.fill = PatternFill(
                    fill_type='solid',
                    fgColor='F4F7FB'
                )

    sheet.freeze_panes = 'A2'

    sheet.auto_filter.ref = sheet.dimensions

    buffer = BytesIO()

    workbook.save(buffer)

    buffer.seek(0)

    return buffer
