from django.shortcuts import render, redirect, get_object_or_404
from .models import Alumno
from .forms import AlumnoForm
from .models import ConceptoPago
from .forms import ConceptoPagoForm
from .models import RecursoFinanciero
from .forms import RecursoFinancieroForm
from .models import Recibo
from .forms import ReciboForm
from .models import BalanceMensual
from .forms import BalanceMensualForm

def alumnos(request):
    form = None
    editar_id = request.GET.get('editar')

    if editar_id:
        alumno = get_object_or_404(
            Alumno,
            id=editar_id
        )

        form = AlumnoForm(
            request.POST or None,
            instance=alumno
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('alumnos')

    else:
        form = AlumnoForm(
            request.POST or None
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('alumnos')

    lista_alumnos = Alumno.objects.all()

    return render(
        request,
        'alumnos.html',
        {
            'alumnos': lista_alumnos,
            'form': form,
            'editando': editar_id
        }
    )

def eliminar_alumno(request, alumno_id):
    alumno = get_object_or_404(
        Alumno,
        id=alumno_id
    )
    
    alumno.delete()
    
    return redirect('alumnos')

def conceptos_pago(request):
    return render(request, 'conceptos_pago.html')

def recursos_financieros(request):
    return render(request, 'recursos_financieros.html')

def recibos(request):
    return render(request, 'recibos.html')

def balance_mensual(request):
    return render(request, 'balance_mensual.html')
from django.http import HttpResponse

def conceptos_pago(request):
    return HttpResponse("Módulo Conceptos de Pago")

def recursos_financieros(request):
    return HttpResponse("Módulo Recursos Financieros")

def recibos(request):
    return HttpResponse("Módulo Recibos")

def balance_mensual(request):
    return HttpResponse("Módulo Balance Mensual")
def conceptos_pago(request):

    editar_id = request.GET.get('editar')

    if editar_id:

        concepto = get_object_or_404(
            ConceptoPago,
            id=editar_id
        )

        form = ConceptoPagoForm(
            request.POST or None,
            instance=concepto
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('conceptos_pago')

    else:

        form = ConceptoPagoForm(
            request.POST or None
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('conceptos_pago')

    conceptos = ConceptoPago.objects.all()

    return render(
        request,
        'conceptos_pago.html',
        {
            'form': form,
            'conceptos': conceptos,
            'editando': editar_id
        }
    )


def eliminar_concepto(request, concepto_id):

    concepto = get_object_or_404(
        ConceptoPago,
        id=concepto_id
    )

    concepto.delete()

    return redirect('conceptos_pago')
def recursos_financieros(request):

    editar_id = request.GET.get('editar')

    if editar_id:

        recurso = get_object_or_404(
            RecursoFinanciero,
            id=editar_id
        )

        form = RecursoFinancieroForm(
            request.POST or None,
            instance=recurso
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('recursos_financieros')

    else:

        form = RecursoFinancieroForm(
            request.POST or None
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('recursos_financieros')

    recursos = RecursoFinanciero.objects.all()

    return render(
        request,
        'recursos_financieros.html',
        {
            'form': form,
            'recursos': recursos,
            'editando': editar_id
        }
    )


def eliminar_recurso(request, recurso_id):

    recurso = get_object_or_404(
        RecursoFinanciero,
        id=recurso_id
    )

    recurso.delete()

    return redirect('recursos_financieros')
def recibos(request):

    editar_id = request.GET.get('editar')

    if editar_id:

        recibo = get_object_or_404(
            Recibo,
            id=editar_id
        )

        form = ReciboForm(
            request.POST or None,
            instance=recibo
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('recibos')

    else:

        form = ReciboForm(
            request.POST or None
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('recibos')

    lista_recibos = Recibo.objects.all()

    return render(
        request,
        'recibos.html',
        {
            'form': form,
            'recibos': lista_recibos,
            'editando': editar_id
        }
    )


def eliminar_recibo(request, recibo_id):

    recibo = get_object_or_404(
        Recibo,
        id=recibo_id
    )

    recibo.delete()

    return redirect('recibos')
def balance_mensual(request):

    editar_id = request.GET.get('editar')

    if editar_id:

        balance = get_object_or_404(
            BalanceMensual,
            id=editar_id
        )

        form = BalanceMensualForm(
            request.POST or None,
            instance=balance
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('balance_mensual')

    else:

        form = BalanceMensualForm(
            request.POST or None
        )

        if request.method == 'POST':
            if form.is_valid():
                form.save()
                return redirect('balance_mensual')

    balances = BalanceMensual.objects.all().order_by('-anio', '-mes')

    return render(
        request,
        'balance_mensual.html',
        {
            'form': form,
            'balances': balances,
            'editando': editar_id
        }
    )


def eliminar_balance(request, balance_id):

    balance = get_object_or_404(
        BalanceMensual,
        id=balance_id
    )

    balance.delete()

    return redirect('balance_mensual')