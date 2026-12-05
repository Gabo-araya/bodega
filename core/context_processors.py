from core.menu import secciones_para


def menu(request):
    """Entrega el menú a base.html. Las páginas sin sesión (login, errores) no lo usan."""
    if not getattr(request, 'user', None) or not request.user.is_authenticated:
        return {}
    return {'menu': secciones_para(request)}
