from django import forms
from .models import Alumno
from .models import ConceptoPago
from .models import RecursoFinanciero
from .models import Recibo
from .models import BalanceMensual

class BalanceMensualForm(forms.ModelForm):

    class Meta:
        model = BalanceMensual
        fields = '__all__'

class ReciboForm(forms.ModelForm):

    class Meta:
        model = Recibo
        fields = [
            'folio',
            'alumno',
            'concepto',
            'recurso',
            'cantidad',
            'importe',
            'estatus',
            'observaciones'
        ]
class RecursoFinancieroForm(forms.ModelForm):

    class Meta:
        model = RecursoFinanciero
        fields = '__all__'

class ConceptoPagoForm(forms.ModelForm):

    class Meta:
        model = ConceptoPago
        fields = '__all__'
class AlumnoForm(forms.ModelForm):

    class Meta:
        model = Alumno
        fields = [
            'matricula',
            'rfc',
            'apellido_paterno',
            'apellido_materno',
            'nombres',
            'carrera',
            'grado',
            'grupo',
            'turno',
            'activo'
        ]