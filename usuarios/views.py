# ============================================
# IMPORTACIONES
# ============================================
from django.shortcuts import render, redirect, get_object_or_404
from .forms import RegistroForm, LoginForm, SubirFacturaForm, CambiarLogoForm, RestaurarLogoForm, CapituloForm, PartidaForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from .models import Factura, Partida, Capitulo, PresupuestoMensual
import xml.etree.ElementTree as ET
from datetime import datetime
from django.http import JsonResponse, HttpResponse
from django.db.models import Q
from django.urls import reverse
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from num2words import num2words
import os
from django.conf import settings
from io import BytesIO
import shutil
from openpyxl import load_workbook
import tempfile
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json
import xlwings as xw
import calendar
from django.core.management import call_command


# ============================================
# FUNCIONES AUXILIARES (Sin decoradores)
# ============================================

def asignar_numero_poliza_secuencial(usuario, anio, mes, fecha=None):
    """
    Asigna el siguiente número de póliza disponible para un usuario, año y mes
    """
    facturas_mes = Factura.objects.filter(
        usuario=usuario,
        anio=anio,
        mes=mes
    ).order_by('fecha')
    
    if not facturas_mes.exists():
        return 1
    
    numeros_existentes = list(facturas_mes.values_list('numero_secuencial', flat=True))
    
    numero = 1
    while numero in numeros_existentes:
        numero += 1
    
    return numero


def reordenar_polizas(usuario, anio, mes):
    """
    Reordena todas las pólizas de un mes según su fecha
    """
    facturas = Factura.objects.filter(
        usuario=usuario,
        anio=anio,
        mes=mes
    ).order_by('fecha')
    
    secuencial = 1
    for factura in facturas:
        factura.numero_secuencial = secuencial
        factura.numero_poliza = str(secuencial)
        factura.save(update_fields=['numero_secuencial', 'numero_poliza'])
        secuencial += 1


def extraer_datos_xml(ruta_xml):
    """
    Extrae datos del XML con manejo de errores y soporte para BOM
    """
    try:
        # Leer el archivo y eliminar BOM si existe
        with open(ruta_xml, 'rb') as f:
            content = f.read()
        
        # Eliminar BOM si está presente
        if content.startswith(b'\xef\xbb\xbf'):
            content = content[3:]
        
        # Guardar temporalmente sin BOM para parsear
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xml', mode='wb') as clean_file:
            clean_file.write(content)
            clean_path = clean_file.name
        
        try:
            # Intentar parsear el XML limpio
            tree = ET.parse(clean_path)
            root = tree.getroot()
        finally:
            # Limpiar archivo temporal
            if os.path.exists(clean_path):
                os.unlink(clean_path)
        
        # Buscar el namespace correcto
        namespace = {}
        if root.tag.startswith('{'):
            namespace_uri = root.tag.split('}')[0].strip('{')
            namespace = {'cfdi': namespace_uri}
        
        comprobante = root
        
        # Extraer datos
        fecha = comprobante.attrib.get('Fecha')
        if not fecha:
            raise ValueError('No se encontró la fecha en el XML')
        
        total = comprobante.attrib.get('Total')
        if not total:
            raise ValueError('No se encontró el total en el XML')
        
        # Buscar emisor
        emisor = comprobante.find('cfdi:Emisor', namespace)
        if emisor is None:
            # Intentar sin namespace
            emisor = comprobante.find('Emisor')
        
        if emisor is None:
            raise ValueError('No se encontró el emisor en el XML')
        
        empresa = emisor.attrib.get('Nombre', '')
        rfc = emisor.attrib.get('Rfc', '')
        
        if not empresa or not rfc:
            raise ValueError('Faltan datos del emisor')
        
        # Convertir fecha
        try:
            fecha_obj = datetime.fromisoformat(fecha.replace('Z', '+00:00')).date()
        except:
            from dateutil import parser
            fecha_obj = parser.parse(fecha).date()
        
        # Convertir total a número
        try:
            monto = float(total.replace(',', ''))
        except:
            monto = float(total)
        
        return {
            'fecha': fecha_obj,
            'empresa': empresa,
            'rfc': rfc,
            'monto': monto,
            'anio': fecha_obj.year,
            'mes': fecha_obj.month
        }
        
    except ET.ParseError as e:
        raise ValueError(f'El archivo XML está corrupto o no es válido: {str(e)}')
    except Exception as e:
        raise ValueError(f'Error al procesar el XML: {str(e)}')


# ============================================
# VISTAS DE AUTENTICACIÓN
# ============================================

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.user
            login(request, user)
            return redirect('dashboard')
    else:
        form = LoginForm()

    return render(request, 'login.html', {'form': form})


def registro(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = RegistroForm()

    return render(request, 'registro.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


# ============================================
# VISTAS PRINCIPALES (Dashboard, Facturas)
# ============================================

@login_required
def dashboard(request):
    anio = request.GET.get('anio')
    if not anio:
        anio = datetime.now().year

    facturas = Factura.objects.filter(
        usuario=request.user,
        anio=anio
    )

    context = {
        'anio': int(anio),
        'facturas': facturas
    }

    return render(request, 'dashboard.html', context)


@login_required
def ver_concentrado(request, anio, mes):
    facturas = Factura.objects.filter(
        usuario=request.user,
        anio=anio,
        mes=mes
    ).order_by('fecha')

    context = {
        'facturas': facturas,
        'anio': anio,
        'mes': mes
    }

    return render(request, 'concentrado.html', context)


# ============================================
# VISTAS DE SUBIDA Y PROCESAMIENTO DE FACTURAS
# ============================================

@login_required
def subir_factura(request):
    if request.method == 'POST':
        form = SubirFacturaForm(request.POST, request.FILES)
        if form.is_valid():
            xml_file = request.FILES['xml']
            pdf_file = request.FILES['pdf']
            
            # VALIDACIÓN 1: Verificar que los archivos no estén vacíos
            if xml_file.size == 0:
                messages.error(request, '❌ El archivo XML está vacío. Por favor, selecciona un archivo válido.')
                return render(request, 'subir_factura.html', {'form': form})
            
            if pdf_file.size == 0:
                messages.error(request, '❌ El archivo PDF está vacío. Por favor, selecciona un archivo válido.')
                return render(request, 'subir_factura.html', {'form': form})
            
            # VALIDACIÓN 2: Verificar la extensión de los archivos
            if not xml_file.name.lower().endswith('.xml'):
                messages.error(request, '❌ El archivo seleccionado como XML debe tener extensión .xml. Parece que seleccionaste un archivo incorrecto.')
                return render(request, 'subir_factura.html', {'form': form})
            
            if not pdf_file.name.lower().endswith('.pdf'):
                messages.error(request, '❌ El archivo seleccionado como PDF debe tener extensión .pdf. Parece que seleccionaste un archivo incorrecto.')
                return render(request, 'subir_factura.html', {'form': form})
            
            # VALIDACIÓN 3: Verificar que el archivo XML realmente sea XML
            try:
                # Leer los primeros bytes para verificar
                xml_file.seek(0)
                first_bytes = xml_file.read(200)
                xml_file.seek(0)
                
                # Verificar si parece un PDF (comienza con %PDF)
                if first_bytes.startswith(b'%PDF'):
                    messages.error(request, '❌ El archivo que seleccionaste como XML parece ser un PDF. Por favor, selecciona el archivo XML correcto.')
                    return render(request, 'subir_factura.html', {'form': form})
                
                # Limpiar BOM (Byte Order Mark) si existe
                if first_bytes.startswith(b'\xef\xbb\xbf'):
                    clean_first_bytes = first_bytes[3:]
                else:
                    clean_first_bytes = first_bytes
                
                # Verificar si comienza con < (inicio de XML) después de limpiar BOM
                if not clean_first_bytes.strip().startswith(b'<'):
                    messages.error(request, '❌ El archivo seleccionado como XML no parece ser un XML válido. Debe comenzar con "<".')
                    return render(request, 'subir_factura.html', {'form': form})
                
                # Verificar si contiene la estructura básica de CFDI
                try:
                    contenido_preview = clean_first_bytes.decode('utf-8', errors='ignore')
                    if 'cfdi' not in contenido_preview.lower() and 'comprobante' not in contenido_preview.lower():
                        messages.warning(request, '⚠️ El archivo XML no parece ser un CFDI válido (no contiene la estructura esperada).')
                except:
                    pass
                    
            except Exception as e:
                messages.error(request, f'❌ Error al leer el archivo XML: {str(e)}')
                return render(request, 'subir_factura.html', {'form': form})
            
            # VALIDACIÓN 4: Verificar que el archivo PDF realmente sea PDF
            try:
                pdf_file.seek(0)
                pdf_header = pdf_file.read(5)
                pdf_file.seek(0)
                
                # Verificar si parece un XML (comienza con <)
                if pdf_header.startswith(b'<'):
                    messages.error(request, '❌ El archivo que seleccionaste como PDF parece ser un XML. Por favor, selecciona el archivo PDF correcto.')
                    return render(request, 'subir_factura.html', {'form': form})
                
                # Verificar si comienza con %PDF (formato PDF)
                if not pdf_header.startswith(b'%PDF'):
                    messages.error(request, '❌ El archivo seleccionado como PDF no parece ser un PDF válido. Debe comenzar con "%PDF".')
                    return render(request, 'subir_factura.html', {'form': form})
                    
            except Exception as e:
                messages.error(request, f'❌ Error al leer el archivo PDF: No es un archivo válido.')
                return render(request, 'subir_factura.html', {'form': form})
            
            # Guardar temporalmente el XML y procesarlo
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix='.xml') as temp_xml:
                    xml_file.seek(0)
                    content = xml_file.read()
                    
                    if content.startswith(b'\xef\xbb\xbf'):
                        content = content[3:]
                    
                    temp_xml.write(content)
                    temp_xml_path = temp_xml.name
                
                try:
                    datos = extraer_datos_xml(temp_xml_path)
                except ET.ParseError as e:
                    os.unlink(temp_xml_path)
                    messages.error(request, '❌ El archivo XML está corrupto o no es un CFDI válido. Por favor, verifica el archivo.')
                    return render(request, 'subir_factura.html', {'form': form})
                except Exception as e:
                    os.unlink(temp_xml_path)
                    messages.error(request, f'❌ Error al procesar el XML: {str(e)}')
                    return render(request, 'subir_factura.html', {'form': form})
                
                os.unlink(temp_xml_path)
                
            except Exception as e:
                messages.error(request, f'❌ Error al procesar los archivos. Por favor, intenta de nuevo.')
                return render(request, 'subir_factura.html', {'form': form})
            
            # Guardar los archivos temporalmente
            temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp', str(request.user.id))
            os.makedirs(temp_dir, exist_ok=True)
            
            xml_temp_path = os.path.join(temp_dir, xml_file.name)
            pdf_temp_path = os.path.join(temp_dir, pdf_file.name)
            
            with open(xml_temp_path, 'wb') as dest:
                dest.write(content)
            
            pdf_file.seek(0)
            with open(pdf_temp_path, 'wb+') as dest:
                for chunk in pdf_file.chunks():
                    dest.write(chunk)
            
            request.session['factura_pendiente'] = {
                'xml': xml_file.name,
                'pdf': pdf_file.name,
                'fecha': datos['fecha'].isoformat(),
                'empresa': datos['empresa'],
                'rfc': datos['rfc'],
                'monto': str(datos['monto']),
                'anio': datos['anio'],
                'mes': datos['mes'],
                'xml_temp_path': xml_temp_path,
                'pdf_temp_path': pdf_temp_path
            }
            
            return redirect('vista_previa', factura_id='temp')
    else:
        form = SubirFacturaForm()
    
    return render(request, 'subir_factura.html', {'form': form})


@login_required
def vista_previa(request, factura_id):
    """
    Vista previa de la factura donde el usuario asigna partida y capítulo
    Ahora maneja tanto facturas temporales como existentes
    """
    factura = None
    es_temporal = (factura_id == 'temp')
    pdf_temp_url = None
    
    if es_temporal:
        datos_pendientes = request.session.get('factura_pendiente')
        if not datos_pendientes:
            messages.error(request, 'No hay una factura pendiente para procesar.')
            return redirect('subir_factura')
        
        from types import SimpleNamespace
        factura = SimpleNamespace()
        factura.id = 'temp'
        factura.fecha = datos_pendientes['fecha']
        factura.empresa = datos_pendientes['empresa']
        factura.rfc = datos_pendientes['rfc']
        factura.monto = datos_pendientes['monto']
        factura.anio = datos_pendientes['anio']
        factura.mes = datos_pendientes['mes']
        factura.xml = None
        factura.pdf = None
        factura.numero_poliza = "Pendiente"
        factura.observacion = ""
        factura.partida_codigo = ""
        factura.partida_nombre = ""
        factura.capitulo_codigo = ""
        factura.capitulo_nombre = ""
        
        pdf_temp_path = datos_pendientes.get('pdf_temp_path')
        if pdf_temp_path and os.path.exists(pdf_temp_path):
            relative_path = os.path.relpath(pdf_temp_path, settings.MEDIA_ROOT)
            pdf_temp_url = settings.MEDIA_URL + relative_path.replace('\\', '/')
        
    else:
        factura = Factura.objects.get(id=factura_id, usuario=request.user)

    if request.method == 'POST':
        if not request.POST.get('partida_codigo'):
            return render(request, 'vista_previa.html', {
                'factura': factura,
                'es_temporal': es_temporal,
                'pdf_temp_url': pdf_temp_url,
                'error': 'Debes seleccionar una partida de las sugerencias'
            })
        
        if es_temporal:
            datos_pendientes = request.session.get('factura_pendiente')
            
            from django.core.files import File
            
            xml_temp_path = datos_pendientes['xml_temp_path']
            pdf_temp_path = datos_pendientes['pdf_temp_path']
            
            fecha_factura = datetime.fromisoformat(datos_pendientes['fecha']).date()
            
            numero_secuencial = asignar_numero_poliza_secuencial(
                request.user,
                datos_pendientes['anio'],
                datos_pendientes['mes'],
                fecha_factura
            )
            
            factura_obj = Factura(
                usuario=request.user,
                xml=File(open(xml_temp_path, 'rb'), name=os.path.basename(xml_temp_path)),
                pdf=File(open(pdf_temp_path, 'rb'), name=os.path.basename(pdf_temp_path)),
                numero_poliza=str(numero_secuencial),
                numero_secuencial=numero_secuencial,
                fecha=fecha_factura,
                empresa=datos_pendientes['empresa'],
                rfc=datos_pendientes['rfc'],
                monto=datos_pendientes['monto'],
                anio=datos_pendientes['anio'],
                mes=datos_pendientes['mes'],
                observacion=request.POST['observacion'],
                partida_codigo=request.POST['partida_codigo'],
                partida_nombre=request.POST['partida_nombre'],
                capitulo_codigo=request.POST['capitulo_codigo'],
                capitulo_nombre=request.POST['capitulo_nombre']
            )
            factura_obj.save()
            
            reordenar_polizas(
                request.user,
                datos_pendientes['anio'],
                datos_pendientes['mes']
            )
            
            os.unlink(xml_temp_path)
            os.unlink(pdf_temp_path)
            
            del request.session['factura_pendiente']
            
            return redirect('dashboard')
        else:
            factura.observacion = request.POST['observacion']
            factura.partida_codigo = request.POST['partida_codigo']
            factura.partida_nombre = request.POST['partida_nombre']
            factura.capitulo_codigo = request.POST['capitulo_codigo']
            factura.capitulo_nombre = request.POST['capitulo_nombre']
            factura.numero_poliza = f"POL-{factura.id}"
            factura.save()
            return redirect('dashboard')

    return render(request, 'vista_previa.html', {
        'factura': factura,
        'es_temporal': es_temporal,
        'pdf_temp_url': pdf_temp_url
    })


@login_required
def eliminar_factura(request, factura_id):
    """
    Vista para eliminar una factura
    """
    factura = get_object_or_404(Factura, id=factura_id, usuario=request.user)
    
    anio = factura.anio
    mes = factura.mes
    usuario = factura.usuario
    
    if request.method == 'POST':
        if factura.xml:
            if os.path.isfile(factura.xml.path):
                os.remove(factura.xml.path)
        if factura.pdf:
            if os.path.isfile(factura.pdf.path):
                os.remove(factura.pdf.path)
        
        factura.delete()
        
        reordenar_polizas(usuario, anio, mes)
        
        return HttpResponseRedirect(request.META.get('HTTP_REFERER', reverse('dashboard')))
    
    return HttpResponseRedirect(reverse('dashboard'))


# ============================================
# VISTAS DE PRESUPUESTO
# ============================================

@login_required
def obtener_presupuesto(request, anio, mes):
    """
    Vista para obtener el presupuesto guardado
    """
    try:
        print(f"🔍 Buscando presupuesto para usuario {request.user.id} - {request.user.email}, año: {anio}, mes: {mes}")
        
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Usuario no autenticado', 'total': 0}, status=401)
        
        presupuesto = PresupuestoMensual.objects.filter(
            usuario=request.user,
            anio=anio,
            mes=mes
        ).first()
        
        if presupuesto:
            total = float(presupuesto.total_disponible)
            print(f"✅ Presupuesto encontrado: ${total}")
            return JsonResponse({
                'total': total,
                'existe': True
            })
        else:
            print(f"ℹ️ No hay presupuesto para {anio}/{mes}")
            return JsonResponse({
                'total': 0,
                'existe': False
            })
        
    except Exception as e:
        print(f"❌ Error en obtener_presupuesto: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': str(e), 'total': 0}, status=500)


@login_required
@require_POST
@csrf_exempt
def guardar_presupuesto(request):
    """
    Vista para guardar el presupuesto disponible en la base de datos
    """
    try:
        print(f"📝 Recibida petición para guardar presupuesto")
        
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Usuario no autenticado'}, status=401)
        
        try:
            data = json.loads(request.body)
            print(f"Datos recibidos: {data}")
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON inválido'}, status=400)
        
        anio = data.get('anio')
        mes = data.get('mes')
        total = data.get('total', 0)
        
        print(f"Procesando: usuario={request.user.id}, año={anio}, mes={mes}, total={total}")
        
        if not anio or not mes:
            return JsonResponse({'error': 'Faltan año o mes'}, status=400)
        
        try:
            total_decimal = float(total)
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Total inválido'}, status=400)
        
        presupuesto, created = PresupuestoMensual.objects.update_or_create(
            usuario=request.user,
            anio=anio,
            mes=mes,
            defaults={'total_disponible': total_decimal}
        )
        
        print(f"✅ Presupuesto guardado: ID={presupuesto.id}, total={presupuesto.total_disponible}, creado={created}")
        
        return JsonResponse({
            'success': True,
            'total': float(presupuesto.total_disponible),
            'created': created,
            'id': presupuesto.id
        })
        
    except Exception as e:
        print(f"❌ Error en guardar_presupuesto: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def validar_presupuesto(request, anio, mes):
    """
    Vista para validar si el presupuesto disponible alcanza para los egresos
    """
    try:
        total_disponible = float(request.GET.get('total_disponible', '0'))
    except (ValueError, TypeError):
        total_disponible = 0
    
    facturas = Factura.objects.filter(
        usuario=request.user,
        anio=anio,
        mes=mes
    ).exclude(partida_codigo='')
    
    total_gastado = sum(float(f.monto) for f in facturas)
    
    if total_disponible < total_gastado:
        return JsonResponse({
            'error': True,
            'message': f'⚠️ El total disponible (${total_disponible:,.2f}) es MENOR al total de egresos (${total_gastado:,.2f}).\n\nPor favor, ingresa una cantidad mayor o igual a ${total_gastado:,.2f}',
            'total_gastado': total_gastado,
            'total_disponible': total_disponible,
            'faltante': total_gastado - total_disponible
        }, status=400)
    
    return JsonResponse({
        'error': False,
        'message': 'OK',
        'total_gastado': total_gastado
    })


# ============================================
# VISTAS DE DESCARGA DE EXCEL
# ============================================

@login_required
def descargar_poliza_excel(request, factura_id):
    factura = get_object_or_404(Factura, id=factura_id, usuario=request.user)

    app = None
    wb = None

    try:
        ruta_plantilla = os.path.join(
            settings.BASE_DIR,
            "plantillas_excel",
            "plantilla_poliza.xlsx"
        )

        ruta_temp = os.path.join(
            tempfile.gettempdir(),
            f"poliza_{factura.id}.xlsx"
        )
        
        app = xw.App(visible=False)
        app.display_alerts = False
        app.screen_updating = False

        wb = app.books.open(ruta_plantilla)
        ws = wb.sheets[0]

        app.api.Calculation = -4135
        
        ws.range("C9").value = ""
        ws.range("AK14").value = ""
        
        # EMPRESA
        empresa_texto = factura.empresa.upper() if factura.empresa else ""
        rango_empresa = ws.range("K12:AK12")
        rango_empresa.api.ClearContents()
        primera_celda = ws.range("K12")
        primera_celda.value = empresa_texto
        rango_empresa.api.WrapText = True
        rango_empresa.api.HorizontalAlignment = -4131
        rango_empresa.api.VerticalAlignment = -4108

        lineas = len(empresa_texto) // 50 + 1
        altura = lineas * 18
        if altura < 25:
            altura = 25
        elif altura > 90:
            altura = 90
        ws.api.Rows(12).RowHeight = altura

        # NÚMERO DE PÓLIZA
        try:
            numero_limpio = int(factura.numero_poliza.split("-")[-1])
        except:
            numero_limpio = factura.id

        celda_poliza = ws.range("AO5")
        if celda_poliza.api.MergeCells:
            rango = celda_poliza.api.MergeArea
            rango.ClearContents()
            celda_real = ws.range(rango.Cells(1,1).Address)
        else:
            celda_poliza.api.ClearContents()
            celda_real = celda_poliza

        celda_real.value = numero_limpio
        celda_real.api.NumberFormat = "0"
        celda_real.api.HorizontalAlignment = -4108
        celda_real.api.VerticalAlignment = -4108

        # FECHA
        meses = [
            "enero","febrero","marzo","abril","mayo","junio",
            "julio","agosto","septiembre","octubre","noviembre","diciembre"
        ]

        fecha_texto = f"{factura.fecha.day} de {meses[factura.fecha.month-1]} de {factura.fecha.year}"
        celda_fecha = ws.range("AJ8")

        if celda_fecha.api.MergeCells:
            rango = celda_fecha.api.MergeArea
            rango.ClearContents()
            celda_real = ws.range(rango.Cells(1,1).Address)
        else:
            celda_fecha.api.ClearContents()
            celda_real = celda_fecha

        celda_real.value = fecha_texto
        celda_real.api.HorizontalAlignment = -4152
        celda_real.api.VerticalAlignment = -4108
        
        # MONTO EN LETRAS
        monto_xml = str(factura.monto).strip()
        monto_xml = monto_xml.replace(",", "")
        monto = float(monto_xml)
        monto = round(monto, 2)

        entero = int(monto)
        decimal = int(round((monto - entero) * 100))
        monto_letra = num2words(entero, lang="es").replace("uno", "un").upper()
        texto = f"SON: {monto_letra} PESOS {decimal:02d}/100"

        for col in [
            "A","B","C","D","E","F","G","H","I","J","K","L","M","N","O","P","Q","R",
            "S","T","U","V","W","X","Y","Z","AA","AB","AC","AD","AE","AF","AG","AH",
            "AI","AJ","AK","AL","AM","AN","AO"
        ]:
            celda = ws.range(f"{col}14")
            if celda.api.MergeCells:
                celda.api.MergeArea.ClearContents()
            else:
                celda.api.ClearContents()

        rango_texto = ws.range("J14:AF14")
        if not rango_texto.api.MergeCells:
            rango_texto.api.Merge()

        celda_real = ws.range(rango_texto.api.Cells(1, 1).Address)
        celda_real.value = texto.strip()
        rango_texto.api.WrapText = True
        rango_texto.api.HorizontalAlignment = -4131
        rango_texto.api.VerticalAlignment = -4108

        longitud = len(texto)
        lineas = longitud // 50 + 1
        altura = max(20, min(80, lineas * 15))
        ws.api.Rows(14).RowHeight = altura

        ws.range("AK14").value = monto

        # PARTIDA
        ws.range("B33").value = str(factura.partida_codigo).strip()
        ws.range("F33").value = str(factura.partida_nombre).upper().strip()
        
        celda_monto = ws.range("AN33")
        celda_monto.value = monto
        celda_monto.api.NumberFormat = '_("$"* #,##0.00_)'
        celda_monto.api.HorizontalAlignment = -4152
        celda_monto.api.VerticalAlignment = -4108

        rango = ws.range("F33:AM33")
        if not rango.api.MergeCells:
            rango.api.Merge()

        rango.api.WrapText = True
        rango.api.HorizontalAlignment = -4131
        rango.api.VerticalAlignment = -4160
        
        ws.range("B33").api.VerticalAlignment = -4160
        ws.range("B33").api.HorizontalAlignment = -4131

        texto_partida = str(factura.partida_nombre)
        lineas = len(texto_partida) // 60 + 1
        altura = lineas * 15
        if altura < 30:
            altura = 30
        elif altura > 120:
            altura = 120
        ws.api.Rows(33).RowHeight = altura

        # OBSERVACIONES
        rango_observacion = "A56:AT56"
        
        try:
            primera_celda_obs = ws.range("A56")
            if primera_celda_obs.api.MergeCells:
                merge_area = primera_celda_obs.api.MergeArea
                merge_area.ClearContents()
                merge_area.UnMerge()
            
            ws.range(rango_observacion).api.Merge()
            
        except Exception as e:
            print(f"Error al limpiar y configurar rango: {e}")
            try:
                ws.range(rango_observacion).value = ""
            except:
                pass
        
        if factura.observacion and factura.observacion.strip():
            observacion_raw = factura.observacion.strip()
            
            if observacion_raw:
                observacion_texto = observacion_raw[0].upper() + observacion_raw[1:].lower()
            else:
                observacion_texto = ""
            
            try:
                celda_obs = ws.range(rango_observacion)
                celda_obs.api.ClearContents()
                celda_obs.value = observacion_texto
                celda_obs.api.WrapText = True
                celda_obs.api.HorizontalAlignment = -4108
                celda_obs.api.VerticalAlignment = -4108
                
                lineas_obs = len(observacion_texto) // 70 + 1
                altura_obs = max(30, min(100, lineas_obs * 18))
                ws.api.Rows(56).RowHeight = altura_obs
                
            except Exception as e:
                print(f"Error al escribir observación: {e}")
                try:
                    ws.range(rango_observacion).value = observacion_texto
                    ws.range(rango_observacion).api.HorizontalAlignment = -4108
                    ws.range(rango_observacion).api.VerticalAlignment = -4108
                except:
                    pass
        else:
            try:
                ws.range(rango_observacion).value = ""
                ws.range(rango_observacion).api.HorizontalAlignment = -4108
                ws.range(rango_observacion).api.VerticalAlignment = -4108
            except:
                pass

        app.api.Calculation = -4105

        wb.save(ruta_temp)
        wb.close()
        app.quit()

        with open(ruta_temp, "rb") as f:
            excel_data = f.read()

        os.remove(ruta_temp)

        response = HttpResponse(
            excel_data,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        filename = f"POLIZA_{factura.numero_poliza}.xlsx"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'

        return response

    except Exception as e:
        import traceback
        if wb:
            try:
                wb.close()
            except:
                pass
        if app:
            try:
                app.quit()
            except:
                pass
        return HttpResponse(
            f"Error:<br><br>{traceback.format_exc()}",
            status=500
        )


@login_required
def descargar_informe_egresos_excel(request, anio, mes):
    from openpyxl.styles import Alignment, Border, Side
    from datetime import date

    total_disponible = float(request.GET.get('total_disponible', '0'))

    facturas = Factura.objects.filter(
        usuario=request.user,
        anio=anio,
        mes=mes
    ).exclude(partida_codigo='').order_by('capitulo_codigo', 'partida_codigo')

    capitulos = {}
    total_gastado = 0

    for f in facturas:
        cap = f.capitulo_codigo
        partida = f.partida_codigo
        monto = float(f.monto)

        total_gastado += monto

        if cap not in capitulos:
            capitulos[cap] = {
                "nombre": f.capitulo_nombre.upper(),
                "partidas": {},
                "total": 0
            }

        if partida not in capitulos[cap]["partidas"]:
            capitulos[cap]["partidas"][partida] = {
                "nombre": f.partida_nombre.upper(),
                "monto": 0
            }

        capitulos[cap]["partidas"][partida]["monto"] += monto
        capitulos[cap]["total"] += monto
        
    if total_disponible < total_gastado:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.GET.get('ajax'):
            return JsonResponse({
                'error': True,
                'message': f'El total disponible (${total_disponible:,.2f}) es menor al total de egresos (${total_gastado:,.2f}). Ingresa una cantidad mayor.',
                'total_gastado': total_gastado
            }, status=400)
        else:
            messages.error(request, f'Error: El total disponible es menor al total de egresos. Total gastado: ${total_gastado:,.2f}')
            return redirect(f'/concentrado/{anio}/{mes}/')
        
    try:
        ruta_plantilla = os.path.join(
            settings.BASE_DIR,
            'plantillas_excel',
            'plantilla_informe_egresos.xlsx'
        )

        wb = load_workbook(ruta_plantilla)
        ws = wb['I. Real Egrsos']
        
        ws.column_dimensions['X'].width = 12
        ws.column_dimensions['Z'].width = 12
        
        wb.calculation.fullCalcOnLoad = True
        
        diagonal = Border(diagonal=Side(style='thin'), diagonalUp=True)
        ws['A9'].border = diagonal
        
        def escribir(sheet, celda, valor):
            for rango in sheet.merged_cells.ranges:
                if celda in rango:
                    celda = rango.start_cell.coordinate
                    break
            sheet[celda] = valor
        
        meses = [
            'ENERO','FEBRERO','MARZO','ABRIL','MAYO','JUNIO',
            'JULIO','AGOSTO','SEPTIEMBRE','OCTUBRE','NOVIEMBRE','DICIEMBRE'
        ]
        
        anio_int = int(anio)
        mes_int = int(mes)
        ultimo_dia = calendar.monthrange(anio_int, mes_int)[1]
        fecha_elaboracion = date(anio_int, mes_int, ultimo_dia)
        fecha_formateada = fecha_elaboracion.strftime("%d/%m/%Y")
        mes_nombre = meses[mes_int - 1]
        
        ws['T6'].alignment = Alignment(horizontal='center')
        ws['X6'].alignment = Alignment(horizontal='center')
        ws['Z6'].alignment = Alignment(horizontal='center')
        
        for celda in ['T6', 'U6', 'V6', 'X6', 'Z6']:
            escribir(ws, celda, "")

        escribir(ws, 'T6', anio_int)
        escribir(ws, 'X6', mes_nombre)
        escribir(ws, 'Z6', fecha_formateada)
        
        for fila in range(10, 26):
            escribir(ws, f'A{fila}', "")
            escribir(ws, f'D{fila}', "")
            escribir(ws, f'X{fila}', "")
            escribir(ws, f'Z{fila}', "")

        fila = 10
        capitulos_ordenados = sorted(
            capitulos.keys(),
            key=lambda x: int(x) if x.isdigit() else 9999
        )
        total_partidas = 0

        for cap_codigo in capitulos_ordenados:
            if fila > 25:
                break

            cap = capitulos[cap_codigo]

            escribir(ws, f'A{fila}', cap_codigo)
            escribir(ws, f'D{fila}', cap["nombre"])
            escribir(ws, f'Z{fila}', cap["total"])
            escribir(ws, f'X{fila}', "")

            ws[f'D{fila}'].alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
            ws[f'X{fila}'].alignment = Alignment(horizontal='left', vertical='center')
            ws[f'Z{fila}'].alignment = Alignment(horizontal='left', vertical='center')
            
            fila += 1

            partidas_ordenadas = sorted(
                cap["partidas"].keys(),
                key=lambda x: int(x) if x.isdigit() else 9999
            )

            for partida_codigo in partidas_ordenadas:
                if fila > 25:
                    break

                partida = cap["partidas"][partida_codigo]

                escribir(ws, f'A{fila}', partida_codigo)
                escribir(ws, f'D{fila}', partida["nombre"])
                escribir(ws, f'X{fila}', partida["monto"])
                escribir(ws, f'Z{fila}', "")

                ws[f'D{fila}'].alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
                ws[f'Z{fila}'].alignment = Alignment(horizontal='left', vertical='center')
                ws[f'X{fila}'].alignment = Alignment(horizontal='left', vertical='center')

                total_partidas += partida["monto"]
                fila += 1

        escribir(ws, 'X26', total_partidas)
        escribir(ws, 'Z26', total_partidas)

        escribir(ws, 'Q29', total_disponible)
        escribir(ws, 'Q30', total_partidas)
        escribir(ws, 'Q31', total_disponible - total_partidas)
        
        for r in range(10, 32):
            ws.row_dimensions[r].height = 25
        
        with tempfile.NamedTemporaryFile(
            suffix='.xlsx',
            delete=False,
            dir=tempfile.gettempdir()
        ) as tmp:
            wb.save(tmp.name)
            tmp_path = tmp.name

        with open(tmp_path, 'rb') as f:
            excel_data = f.read()

        os.unlink(tmp_path)

        response = HttpResponse(
            excel_data,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

        filename = f"informe_egresos_{anio}_{mes:02d}.xlsx"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        return response

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return HttpResponse(
            f"Error al generar Excel: {str(e)}",
            status=500
        )


# ============================================
# VISTAS DE BÚSQUEDA DE PARTIDAS Y CAPÍTULOS
# ============================================

@login_required
def buscar_partidas(request):
    """
    Búsqueda de partidas
    """
    texto = request.GET.get('q', '').strip()
    
    if len(texto) < 3:
        return JsonResponse([], safe=False)
    
    palabras_ignorar = ['de', 'la', 'el', 'los', 'las', 'y', 'para', 'con', 'por', 'a', 'en', 'un', 'una']
    palabras = [p for p in texto.split() if p.lower() not in palabras_ignorar and len(p) > 2]
    
    if not palabras:
        palabras = [p for p in texto.split() if len(p) > 2]
    
    filtro_and = Q()
    for palabra in palabras:
        filtro_and &= (Q(nombre__icontains=palabra) | Q(keywords__icontains=palabra))
    
    partidas_and = Partida.objects.filter(filtro_and).select_related('capitulo')
    
    if len(partidas_and) > 0:
        partidas = partidas_and[:6]
    else:
        filtro_or = Q()
        for palabra in palabras:
            filtro_or |= Q(nombre__icontains=palabra)
            filtro_or |= Q(keywords__icontains=palabra)
        
        todas_partidas = Partida.objects.filter(filtro_or).select_related('capitulo')
        
        partidas_con_score = []
        for p in todas_partidas:
            score = 0
            texto_completo = f"{p.nombre} {p.keywords}".lower()
            for palabra in palabras:
                if palabra.lower() in texto_completo:
                    score += 1
            partidas_con_score.append((score, p))
        
        partidas_con_score.sort(reverse=True, key=lambda x: x[0])
        partidas = [p for score, p in partidas_con_score[:6]]
    
    resultados = []
    for p in partidas:
        resultados.append({
            'partida_codigo': p.codigo,
            'partida_nombre': p.nombre,
            'capitulo_codigo': p.capitulo.codigo,
            'capitulo_nombre': p.capitulo.nombre
        })
    
    return JsonResponse(resultados, safe=False)


@login_required
def listar_todas_partidas(request):
    """
    Vista que devuelve TODAS las partidas disponibles en el sistema
    para mostrarlas como fallback cuando la búsqueda no encuentra resultados
    """
    try:
        todas_partidas = Partida.objects.select_related('capitulo').all().order_by('codigo')
        
        resultados = []
        for p in todas_partidas:
            resultados.append({
                'partida_codigo': p.codigo,
                'partida_nombre': p.nombre,
                'capitulo_codigo': p.capitulo.codigo,
                'capitulo_nombre': p.capitulo.nombre
            })
        
        return JsonResponse(resultados, safe=False)
    
    except Exception as e:
        print(f"Error al listar partidas: {str(e)}")
        return JsonResponse([], safe=False)


@login_required
def buscar_capitulos(request):
    """
    Vista que devuelve capítulos filtrados por código o nombre
    """
    texto = request.GET.get('q', '').strip()
    
    if len(texto) < 2:
        return JsonResponse([], safe=False)
    
    try:
        capitulos = Capitulo.objects.filter(
            Q(codigo__icontains=texto) | Q(nombre__icontains=texto)
        ).order_by('codigo')[:10]
        
        resultados = []
        for c in capitulos:
            resultados.append({
                'id': c.id,
                'codigo': c.codigo,
                'nombre': c.nombre
            })
        
        return JsonResponse(resultados, safe=False)
    
    except Exception as e:
        print(f"Error al buscar capítulos: {str(e)}")
        return JsonResponse([], safe=False)


@login_required
def listar_todos_capitulos(request):
    """
    Vista que devuelve TODOS los capítulos disponibles
    """
    try:
        capitulos = Capitulo.objects.all().order_by('codigo')
        
        resultados = []
        for c in capitulos:
            resultados.append({
                'id': c.id,
                'codigo': c.codigo,
                'nombre': c.nombre
            })
        
        return JsonResponse(resultados, safe=False)
    
    except Exception as e:
        print(f"Error al listar capítulos: {str(e)}")
        return JsonResponse([], safe=False)


# ============================================
# VISTAS CRUD DE CAPÍTULOS
# ============================================

@login_required
def listar_capitulos(request):
    """Lista todos los capítulos"""
    capitulos = Capitulo.objects.all().order_by('codigo')
    return render(request, 'capitulos/lista.html', {'capitulos': capitulos})


@login_required
def crear_capitulo(request):
    """
    Vista para crear un nuevo capítulo
    """
    if request.method == 'POST':
        form = CapituloForm(request.POST)
        if form.is_valid():
            capitulo = form.save()
            messages.success(request, f'Capítulo {capitulo.codigo} - {capitulo.nombre} creado exitosamente.')
            return redirect('listar_capitulos')
    else:
        form = CapituloForm()
    
    return render(request, 'capitulos/form.html', {
        'form': form,
        'titulo': 'Crear Nuevo Capítulo',
        'accion': 'Crear Capítulo'
    })


@login_required
def editar_capitulo(request, capitulo_id):
    """
    Vista para editar un capítulo existente
    """
    capitulo = get_object_or_404(Capitulo, id=capitulo_id)
    
    if request.method == 'POST':
        form = CapituloForm(request.POST, instance=capitulo)
        if form.is_valid():
            capitulo = form.save()
            messages.success(request, f'Capítulo {capitulo.codigo} actualizado exitosamente.')
            return redirect('listar_capitulos')
    else:
        form = CapituloForm(instance=capitulo)
    
    return render(request, 'capitulos/form.html', {
        'form': form,
        'titulo': 'Editar Capítulo',
        'accion': 'Actualizar Capítulo',
        'capitulo': capitulo
    })


@login_required
def eliminar_capitulo(request, capitulo_id):
    """
    Vista para eliminar un capítulo (con confirmación)
    """
    capitulo = get_object_or_404(Capitulo, id=capitulo_id)
    
    partidas_asociadas = Partida.objects.filter(capitulo=capitulo).count()
    
    if request.method == 'POST':
        if partidas_asociadas > 0:
            messages.error(request, f'No se puede eliminar el capítulo porque tiene {partidas_asociadas} partida(s) asociada(s).')
        else:
            capitulo.delete()
            messages.success(request, f'Capítulo {capitulo.codigo} eliminado exitosamente.')
        return redirect('listar_capitulos')
    
    return render(request, 'capitulos/confirmar_eliminar.html', {
        'capitulo': capitulo,
        'partidas_asociadas': partidas_asociadas
    })


# ============================================
# VISTAS CRUD DE PARTIDAS
# ============================================

@login_required
def listar_partidas(request):
    """Lista todas las partidas"""
    partidas = Partida.objects.select_related('capitulo').all().order_by('capitulo__codigo', 'codigo')
    return render(request, 'partidas/lista.html', {'partidas': partidas})


@login_required
def crear_partida(request):
    """
    Vista para crear una nueva partida
    """
    if not Capitulo.objects.exists():
        messages.warning(request, 'Primero debes crear al menos un capítulo antes de agregar partidas.')
        return redirect('crear_capitulo')
    
    if request.method == 'POST':
        form = PartidaForm(request.POST)
        if form.is_valid():
            partida = form.save()
            messages.success(request, f'Partida {partida.codigo} - {partida.nombre} creada exitosamente.')
            return redirect('listar_partidas')
    else:
        form = PartidaForm()
    
    return render(request, 'partidas/form.html', {
        'form': form,
        'titulo': 'Crear Nueva Partida',
        'accion': 'Crear Partida',
        'hay_capitulos': Capitulo.objects.exists()
    })


@login_required
def editar_partida(request, partida_id):
    """
    Vista para editar una partida existente
    """
    partida = get_object_or_404(Partida, id=partida_id)
    
    if request.method == 'POST':
        form = PartidaForm(request.POST, instance=partida)
        if form.is_valid():
            partida = form.save()
            messages.success(request, f'Partida {partida.codigo} actualizada exitosamente.')
            return redirect('listar_partidas')
    else:
        form = PartidaForm(instance=partida)
    
    return render(request, 'partidas/form.html', {
        'form': form,
        'titulo': 'Editar Partida',
        'accion': 'Actualizar Partida',
        'partida': partida,
        'hay_capitulos': Capitulo.objects.exists()
    })


@login_required
def eliminar_partida(request, partida_id):
    """
    Vista para eliminar una partida (con confirmación)
    """
    partida = get_object_or_404(Partida, id=partida_id)
    
    if request.method == 'POST':
        partida.delete()
        messages.success(request, f'Partida {partida.codigo} eliminada exitosamente.')
        return redirect('listar_partidas')
    
    return render(request, 'partidas/confirmar_eliminar.html', {
        'partida': partida
    })


# ============================================
# VISTAS DE CONFIGURACIÓN DE LOGO
# ============================================

@login_required
def configurar_logo(request):
    """
    Vista para que el usuario pueda cambiar su logo personalizado
    """
    if request.method == 'POST':
        form = CambiarLogoForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            if request.user.logo:
                old_logo_path = request.user.logo.path
                if os.path.isfile(old_logo_path):
                    try:
                        os.remove(old_logo_path)
                    except:
                        pass
            
            form.save()
            return redirect('dashboard')
    else:
        form = CambiarLogoForm(instance=request.user)
    
    return render(request, 'configurar_logo.html', {
        'form': form,
        'titulo': 'Configurar Logo Personalizado',
        'tiene_logo': request.user.logo and hasattr(request.user.logo, 'url')
    })


@login_required
def restaurar_logo_original(request):
    """
    Vista para restaurar los valores originales (logo, nombre, lema)
    """
    if request.method == 'POST':
        form = RestaurarLogoForm(request.POST)
        if form.is_valid() and form.cleaned_data.get('confirmar'):
            if request.user.logo:
                logo_path = request.user.logo.path
                if os.path.isfile(logo_path):
                    try:
                        os.remove(logo_path)
                    except:
                        pass
            
            request.user.logo = None
            request.user.nombre_empresa = None
            request.user.lema_empresa = None
            request.user.save()
            
            return redirect('dashboard')
    
    return redirect('configurar_logo')


@login_required
def previsualizar_logo(request):
    """
    API simple para obtener la URL del logo actual (útil para AJAX)
    """
    logo_url = request.user.get_logo_url()
    return JsonResponse({
        'tiene_logo': logo_url is not None,
        'logo_url': logo_url if logo_url else '/static/images/LogoContaFlow.png'
    })


# ============================================
# VISTAS DE UTILERÍA
# ============================================

@login_required
def limpiar_temp(request):
    """
    Limpia archivos temporales del usuario actual
    """
    temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp', str(request.user.id))
    if os.path.exists(temp_dir):
        import shutil
        shutil.rmtree(temp_dir)
        messages.success(request, 'Archivos temporales limpiados.')
    return redirect('dashboard')