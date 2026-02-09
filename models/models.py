from odoo import api, fields, models
from odoo.exceptions import ValidationError

usuario_id = fields.Many2one(comodel_name='prueba.usuario', string='Usuario')


class Entidad(models.Model):
    _name = 'prueba.entidad'
    _description = 'Entidad (Emisor/Receptor)'
    _order = 'name, id'

    active = fields.Boolean(default=True)

    entity_type = fields.Selection(
        selection=[
            ('company', 'Persona jurídica (empresa)'),
            ('person', 'Persona física'),
        ],
        string='Tipo de entidad',
        required=True,
        default='company',
    )
    name = fields.Char(string='Nombre / Razón social', required=True)
    trade_name = fields.Char(string='Nombre comercial')
    vat = fields.Char(string='NIF/CIF/NIE', required=True, index=True)

    residence_type_code = fields.Selection(
        selection=[
            ('R', 'Residente (España)'),
            ('U', 'Residente (UE)'),
            ('E', 'No residente'),
        ],
        string='ResidenceTypeCode',
        required=True,
        default='R',
        help='Código Facturae ResidenceTypeCode (R/U/E).',
    )

    first_surname = fields.Char(string='Primer apellido')
    second_surname = fields.Char(string='Segundo apellido')

    email = fields.Char(string='Email')
    phone = fields.Char(string='Teléfono')
    website = fields.Char(string='Web')
    contact_person = fields.Char(string='Persona de contacto')

    street = fields.Char(string='Dirección')
    street2 = fields.Char(string='Dirección (2)')
    zip = fields.Char(string='C.P.')
    city = fields.Char(string='Población')
    state_id = fields.Many2one(comodel_name='res.country.state', string='Provincia')
    country_id = fields.Many2one(comodel_name='res.country', string='País')

    def name_get(self):
        result = []
        for record in self:
            display = record.name
            if record.vat:
                display = f'{display} ({record.vat})'
            result.append((record.id, display))
        return result

    @api.constrains('entity_type', 'name', 'first_surname', 'vat')
    def _check_minimum_identification(self):
        for record in self:
            if record.entity_type == 'person' and not record.first_surname:
                raise ValidationError('Para persona física debes indicar al menos el primer apellido.')
            if not record.vat:
                raise ValidationError('Debes indicar un NIF/CIF/NIE.')


class Factura(models.Model):
    _name = 'prueba.factura'
    _description = 'Factura (España / Facturae)'
    _order = 'issue_date desc, id desc'

    _sql_constraints = [
        ('uniq_serie_numero', 'unique(serie, numero)', 'La combinación Serie + Número debe ser única.'),
    ]

    state = fields.Selection(
        selection=[
            ('draft', 'Borrador'),
            ('posted', 'Confirmada'),
            ('cancel', 'Cancelada'),
        ],
        string='Estado',
        required=True,
        default='draft',
    )

    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Compañía',
        required=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(
        comodel_name='res.currency',
        string='Moneda',
        required=True,
        default=lambda self: self.env.company.currency_id,
    )

    invoice_type = fields.Selection(
        selection=[
            ('F1', 'F1 - Factura'),
            ('F2', 'F2 - Factura simplificada'),
            ('R1', 'R1 - Rectificativa (sustitución)'),
            ('R2', 'R2 - Rectificativa (diferencias)'),
        ],
        string='Tipo de factura',
        required=True,
        default='F1',
        help='Códigos habituales de Facturae (InvoiceTypeCode).',
    )

    serie = fields.Char(string='Serie', required=True, default='A')
    numero = fields.Char(string='Número', required=True)
    name = fields.Char(string='Factura', compute='_compute_name', store=True)

    issue_date = fields.Date(string='Fecha de emisión', required=True, default=fields.Date.context_today)
    operation_date = fields.Date(string='Fecha de operación')

    issuer_id = fields.Many2one(
        comodel_name='prueba.entidad',
        string='Emisor',
        required=True,
        ondelete='restrict',
    )
    receiver_id = fields.Many2one(
        comodel_name='prueba.entidad',
        string='Receptor',
        required=True,
        ondelete='restrict',
    )

    line_ids = fields.One2many(
        comodel_name='prueba.factura.linea',
        inverse_name='factura_id',
        string='Líneas',
        copy=True,
    )

    payment_method = fields.Selection(
        selection=[
            ('transfer', 'Transferencia'),
            ('direct_debit', 'Domiciliación'),
            ('cash', 'Efectivo'),
            ('card', 'Tarjeta'),
        ],
        string='Medio de pago',
    )
    due_date = fields.Date(string='Vencimiento')
    notes = fields.Text(string='Notas')

    amount_untaxed = fields.Monetary(string='Base imponible', compute='_compute_amounts', store=True)
    amount_tax = fields.Monetary(string='IVA', compute='_compute_amounts', store=True)
    amount_withholding = fields.Monetary(string='IRPF', compute='_compute_amounts', store=True)
    amount_total = fields.Monetary(string='Total', compute='_compute_amounts', store=True)

    @api.depends('serie', 'numero')
    def _compute_name(self):
        for record in self:
            if record.serie and record.numero:
                record.name = f'{record.serie}/{record.numero}'
            else:
                record.name = record.numero or '/'

    @api.depends('line_ids.subtotal', 'line_ids.iva_amount', 'line_ids.irpf_amount')
    def _compute_amounts(self):
        for record in self:
            untaxed = sum(record.line_ids.mapped('subtotal'))
            tax = sum(record.line_ids.mapped('iva_amount'))
            withholding = sum(record.line_ids.mapped('irpf_amount'))
            record.amount_untaxed = untaxed
            record.amount_tax = tax
            record.amount_withholding = withholding
            record.amount_total = untaxed + tax - withholding

    @api.constrains('issuer_id', 'receiver_id')
    def _check_parties(self):
        for record in self:
            if record.issuer_id and record.receiver_id and record.issuer_id == record.receiver_id:
                raise ValidationError('El emisor y el receptor no pueden ser la misma entidad.')


class FacturaLinea(models.Model):
    _name = 'prueba.factura.linea'
    _description = 'Línea de factura (España / Facturae)'
    _order = 'sequence, id'

    factura_id = fields.Many2one(
        comodel_name='prueba.factura',
        string='Factura',
        required=True,
        ondelete='cascade',
    )
    currency_id = fields.Many2one(related='factura_id.currency_id', store=True, readonly=True)

    sequence = fields.Integer(default=10)
    name = fields.Char(string='Descripción', required=True)
    quantity = fields.Float(string='Cantidad', required=True, default=1.0, digits=(16, 2))
    unit_of_measure = fields.Char(string='Unidad', default='ud')

    price_unit = fields.Monetary(string='Precio unitario', required=True, default=0.0)
    discount = fields.Float(string='Descuento (%)', default=0.0, digits=(16, 2))

    iva_rate = fields.Float(string='IVA (%)', default=21.0, digits=(16, 2))
    irpf_rate = fields.Float(string='IRPF (%)', default=0.0, digits=(16, 2))

    subtotal = fields.Monetary(string='Base', compute='_compute_amounts', store=True)
    iva_amount = fields.Monetary(string='Importe IVA', compute='_compute_amounts', store=True)
    irpf_amount = fields.Monetary(string='Importe IRPF', compute='_compute_amounts', store=True)
    total = fields.Monetary(string='Total línea', compute='_compute_amounts', store=True)

    @api.depends('quantity', 'price_unit', 'discount', 'iva_rate', 'irpf_rate', 'currency_id')
    def _compute_amounts(self):
        for line in self:
            currency = line.currency_id or line.env.company.currency_id
            base = (line.quantity or 0.0) * (line.price_unit or 0.0)
            if line.discount:
                base *= (1.0 - (line.discount / 100.0))
            base = currency.round(base)
            iva_amount = currency.round(base * (line.iva_rate or 0.0) / 100.0)
            irpf_amount = currency.round(base * (line.irpf_rate or 0.0) / 100.0)
            line.subtotal = base
            line.iva_amount = iva_amount
            line.irpf_amount = irpf_amount
            line.total = base + iva_amount - irpf_amount
