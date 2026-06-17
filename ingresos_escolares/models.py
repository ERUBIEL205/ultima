from django.db import models

class Alumno(models.Model):
    matricula = models.CharField(
        max_length=30,
        unique=True
    )

    rfc = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    apellido_paterno = models.CharField(
        max_length=100
    )

    apellido_materno = models.CharField(
        max_length=100
    )

    nombres = models.CharField(
        max_length=200
    )

    carrera = models.CharField(
        max_length=100,
        default=''
    )

    grado = models.CharField(
        max_length=20
    )

    grupo = models.CharField(
        max_length=20
    )

    turno = models.CharField(
        max_length=20
    )

    activo = models.BooleanField(
        default=True
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.nombres} {self.apellido_paterno} {self.apellido_materno}"


class ConceptoPago(models.Model):
    clave = models.CharField(
        max_length=20,
        unique=True
    )

    concepto = models.CharField(
        max_length=200
    )

    cuota = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    grupo = models.CharField(
        max_length=20
    )

    subgrupo = models.CharField(
        max_length=20
    )

    def __str__(self):
        return f"{self.clave} - {self.concepto}"


class RecursoFinanciero(models.Model):
    nombre = models.CharField(
        max_length=200
    )

    descripcion = models.TextField(
        blank=True,
        null=True
    )

    activo = models.BooleanField(
        default=True
    )

    def __str__(self):
        return self.nombre


class Recibo(models.Model):
    ESTATUS_CHOICES = (
        ('PAGADO', 'Pagado'),
        ('PENDIENTE', 'Pendiente'),
    )

    folio = models.CharField(
        max_length=50,
        unique=True
    )

    fecha = models.DateField(
        auto_now_add=True
    )

    alumno = models.ForeignKey(
        Alumno,
        on_delete=models.CASCADE,
        related_name='recibos'
    )

    concepto = models.ForeignKey(
        ConceptoPago,
        on_delete=models.PROTECT
    )

    recurso = models.ForeignKey(
        RecursoFinanciero,
        on_delete=models.PROTECT
    )

    cantidad = models.PositiveIntegerField(
        default=1
    )

    importe = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    estatus = models.CharField(
        max_length=20,
        choices=ESTATUS_CHOICES,
        default='PAGADO'
    )

    observaciones = models.TextField(
        blank=True,
        null=True
    )

    fecha_registro = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.folio


class BalanceMensual(models.Model):
    mes = models.IntegerField()

    anio = models.IntegerField()

    saldo_anterior = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    ingresos = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    total_disponible = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    fecha_corte = models.DateField()

    class Meta:
        unique_together = ('mes', 'anio')

    def __str__(self):
        return f"{self.mes}/{self.anio}"