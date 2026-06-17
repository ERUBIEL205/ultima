from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UsuarioManager(BaseUserManager):

    def create_user(self, email, username, password=None):
        if not email:
            raise ValueError('El usuario debe tener un correo')

        email = self.normalize_email(email)

        usuario = self.model(
            email=email,
            username=username,
        )

        usuario.set_password(password)
        usuario.save(using=self._db)

        return usuario

    def create_superuser(self, email, username, password):

        usuario = self.create_user(
            email=email,
            username=username,
            password=password,
        )

        usuario.is_staff = True
        usuario.is_superuser = True
        usuario.save(using=self._db)

        return usuario


class Usuario(AbstractBaseUser, PermissionsMixin):

    email = models.EmailField(unique=True)
    username = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    date_joined = models.DateTimeField(auto_now_add=True)
    
    # Logo personalizado
    logo = models.ImageField(
        upload_to='logos/',
        blank=True,
        null=True,
        help_text="Logo personalizado para tu dashboard"
    )
    
    #CAMPOS PARA PERSONALIZACIÓN
    nombre_empresa = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        default='ContaFlow',
        help_text="Nombre de tu empresa o institución"
    )
    
    lema_empresa = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        default='Organiza, clasifica, descarga y crece',
        help_text="Lema o frase personalizada"
    )

    objects = UsuarioManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'usuarios_usuario'

    def __str__(self):
        return self.email
    
    def get_logo_url(self):
        """Retorna la URL del logo personalizado o None si no tiene"""
        if self.logo and hasattr(self.logo, 'url') and self.logo.url:
            return self.logo.url
        return None
    
    def get_nombre_empresa(self):
        """Retorna el nombre de la empresa o el valor por defecto"""
        return self.nombre_empresa if self.nombre_empresa else 'ContaFlow'
    
    def get_lema_empresa(self):
        """Retorna el lema de la empresa o el valor por defecto"""
        return self.lema_empresa if self.lema_empresa else 'Organiza, clasifica, descarga y crece'


class Capitulo(models.Model):

    codigo = models.CharField(max_length=10)
    nombre = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class Partida(models.Model):

    codigo = models.CharField(max_length=20)
    nombre = models.CharField(max_length=255)
    capitulo = models.ForeignKey(Capitulo, on_delete=models.CASCADE)

    # Campo para palabras clave
    keywords = models.TextField(
        blank=True,
        help_text="Palabras clave separadas por comas o espacios para mejorar la búsqueda"
    )

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

class Factura(models.Model):
    usuario = models.ForeignKey('Usuario', on_delete=models.CASCADE)
    numero_poliza = models.CharField(max_length=50)
    
    
    numero_secuencial = models.IntegerField(null=True, blank=True, help_text="Número secuencial de la póliza en el mes")
    
    fecha = models.DateField()
    empresa = models.CharField(max_length=255)
    rfc = models.CharField(max_length=20)
    capitulo_codigo = models.CharField(max_length=10)
    capitulo_nombre = models.CharField(max_length=255)
    partida_codigo = models.CharField(max_length=20)
    partida_nombre = models.CharField(max_length=255)
    observacion = models.TextField()
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    xml = models.FileField(upload_to='xml/')
    pdf = models.FileField(upload_to='pdf/')
    anio = models.IntegerField()
    mes = models.IntegerField()
    creado = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['fecha']  

#Ingreso

class PresupuestoMensual(models.Model):
    """
    Modelo para guardar el presupuesto disponible por usuario, año y mes
    """
    usuario = models.ForeignKey('Usuario', on_delete=models.CASCADE, related_name='presupuestos')
    anio = models.IntegerField()
    mes = models.IntegerField()
    total_disponible = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    actualizado = models.DateTimeField(auto_now=True)
    
    class Meta:
        # Un único presupuesto por usuario/año/mes
        unique_together = ['usuario', 'anio', 'mes']
        db_table = 'usuarios_presupuesto_mensual'
    
    def __str__(self):
        meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 
                 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
        nombre_mes = meses[self.mes-1] if 1 <= self.mes <= 12 else str(self.mes)
        return f"{self.usuario.email} - {nombre_mes} {self.anio}: ${self.total_disponible}"