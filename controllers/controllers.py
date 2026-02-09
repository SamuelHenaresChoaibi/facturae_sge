# from odoo import http


# class FacturaeSge(http.Controller):
#     @http.route('/facturae_sge/facturae_sge', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/facturae_sge/facturae_sge/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('facturae_sge.listing', {
#             'root': '/facturae_sge/facturae_sge',
#             'objects': http.request.env['facturae_sge.facturae_sge'].search([]),
#         })

#     @http.route('/facturae_sge/facturae_sge/objects/<model("facturae_sge.facturae_sge"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('facturae_sge.object', {
#             'object': obj
#         })

