from django import template
from django.templatetags.static import static

register = template.Library()

@register.simple_tag(takes_context=True)
def get_logo_url(context):
    """
    Template tag para obtener la URL del logo:
    - Si el usuario tiene logo personalizado, usa ese
    - Si no, usa el logo por defecto de static
    """
    request = context.get('request')
    
    if request and request.user.is_authenticated:
        try:
            if request.user.logo and hasattr(request.user.logo, 'url') and request.user.logo.url:
                return request.user.logo.url
        except:
            pass
    
    return static('images/LogoContaFlow.png')


@register.simple_tag(takes_context=True)
def get_nombre_empresa(context):
    """
    Template tag para obtener el nombre de la empresa personalizado
    """
    request = context.get('request')
    
    if request and request.user.is_authenticated:
        try:
            return request.user.get_nombre_empresa()
        except:
            pass
    
    return 'ContaFlow'


@register.simple_tag(takes_context=True)
def get_lema_empresa(context):
    """
    Template tag para obtener el lema de la empresa personalizado
    """
    request = context.get('request')
    
    if request and request.user.is_authenticated:
        try:
            return request.user.get_lema_empresa()
        except:
            pass
    
    return 'Organiza, clasifica, descarga y crece'


@register.simple_tag(takes_context=True)
def tiene_personalizacion_completa(context):
    """
    Verifica si el usuario tiene personalización completa (logo + nombre + lema)
    """
    request = context.get('request')
    
    if request and request.user.is_authenticated:
        try:
            tiene_logo = bool(request.user.logo and request.user.logo.url)
            tiene_nombre = bool(request.user.nombre_empresa)
            tiene_lema = bool(request.user.lema_empresa)
            return tiene_logo and tiene_nombre and tiene_lema
        except:
            pass
    
    return False