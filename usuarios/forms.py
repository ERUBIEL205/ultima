from django import forms
from .models import Usuario
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import authenticate
from django import forms
from .models import Factura
from .models import Capitulo, Partida 

class RegistroForm(forms.ModelForm):

    password = forms.CharField(
        widget=forms.PasswordInput,
        min_length=8,
        label="Contraseña"
    )

    confirmar_password = forms.CharField(
        widget=forms.PasswordInput,
        label="Confirmar contraseña"
    )

    class Meta:
        model = Usuario
        fields = ['username', 'email', 'password']

    def clean_email(self):
        email = self.cleaned_data.get('email')

        if Usuario.objects.filter(email=email).exists():
            raise forms.ValidationError("Este correo ya está registrado")

        return email

    def clean_password(self):
        password = self.cleaned_data.get('password')
        validate_password(password)
        return password

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get("password")
        confirmar = cleaned_data.get("confirmar_password")

        if password != confirmar:
            raise forms.ValidationError("Las contraseñas no coinciden")

        return cleaned_data

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.set_password(self.cleaned_data["password"])
        if commit:
            usuario.save()
        return usuario

class LoginForm(forms.Form):

    email = forms.EmailField(label="Correo")

    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Contraseña"
    )

    def clean(self):

        email = self.cleaned_data.get("email")
        password = self.cleaned_data.get("password")

        user = authenticate(email=email, password=password)

        if not user:
            raise forms.ValidationError("Correo o contraseña incorrectos")

        self.user = user

        return self.cleaned_data

class SubirFacturaForm(forms.ModelForm):

    class Meta:

        model = Factura

        fields = ['xml', 'pdf']
        


class CapituloForm(forms.ModelForm):
    """
    Formulario para crear y editar capítulos
    """
    class Meta:
        model = Capitulo
        fields = ['codigo', 'nombre']
        widgets = {
            'codigo': forms.TextInput(attrs={'placeholder': 'Ej: 1000'}),
            'nombre': forms.TextInput(attrs={'placeholder': 'Ej: SERVICIOS PERSONALES'}),
        }
        labels = {
            'codigo': 'Código del capítulo',
            'nombre': 'Nombre del capítulo',
        }
    
    def clean_codigo(self):
        """Validar que no exista un capítulo con el mismo código"""
        codigo = self.cleaned_data.get('codigo')
        
        # Si estamos editando (la instancia ya existe), excluimos la instancia actual
        if self.instance and self.instance.pk:
            if Capitulo.objects.filter(codigo=codigo).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError("Ya existe un capítulo con este código")
        else:
            # Si es nuevo, verificamos que no exista
            if Capitulo.objects.filter(codigo=codigo).exists():
                raise forms.ValidationError("Ya existe un capítulo con este código")
        
        return codigo
    
    def clean_nombre(self):
        """Validar que no exista un capítulo con el mismo nombre (opcional pero recomendado)"""
        nombre = self.cleaned_data.get('nombre')
        
        if self.instance and self.instance.pk:
            if Capitulo.objects.filter(nombre__iexact=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError("Ya existe un capítulo con este nombre")
        else:
            if Capitulo.objects.filter(nombre__iexact=nombre).exists():
                raise forms.ValidationError("Ya existe un capítulo con este nombre")
        
        return nombre


class PartidaForm(forms.ModelForm):
    """
    Formulario para crear y editar partidas
    """
    class Meta:
        model = Partida
        fields = ['codigo', 'nombre', 'capitulo', 'keywords']
        widgets = {
            'codigo': forms.TextInput(attrs={'placeholder': 'Ej: 11101'}),
            'nombre': forms.TextInput(attrs={'placeholder': 'Ej: Dietas'}),
            'capitulo': forms.Select(attrs={'class': 'select-capitulo'}),
            'keywords': forms.Textarea(attrs={
                'placeholder': 'Describe detalladamente los productos o servicios específicos de esta partida. Ej: materiales de oficina, papelería, folders...',
                'rows': 4
            }),
        }
        labels = {
            'codigo': 'Código de la partida',
            'nombre': 'Nombre de la partida',
            'capitulo': 'Capítulo al que pertenece',
            'keywords': 'Descripción detallada / Palabras clave',
        }
        help_texts = {
            'keywords': 'Esta descripción se usará para buscar la partida cuando el usuario escriba una observación. Incluye productos, servicios y términos específicos.',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Personalizar el queryset de capítulos para que solo muestre los existentes
        self.fields['capitulo'].queryset = Capitulo.objects.all().order_by('codigo')
        # Añadir un atributo para verificar si hay capítulos disponibles
        self.hay_capitulos = Capitulo.objects.exists()
    
    def clean_codigo(self):
        """Validar que no exista una partida con el mismo código"""
        codigo = self.cleaned_data.get('codigo')
        
        if self.instance and self.instance.pk:
            if Partida.objects.filter(codigo=codigo).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError("Ya existe una partida con este código")
        else:
            if Partida.objects.filter(codigo=codigo).exists():
                raise forms.ValidationError("Ya existe una partida con este código")
        
        return codigo
    
    def clean_nombre(self):
        """Validar que no exista una partida con el mismo nombre dentro del mismo capítulo"""
        nombre = self.cleaned_data.get('nombre')
        capitulo = self.cleaned_data.get('capitulo')
        
        if capitulo:  # Solo validar si hay capítulo seleccionado
            if self.instance and self.instance.pk:
                if Partida.objects.filter(
                    nombre__iexact=nombre, 
                    capitulo=capitulo
                ).exclude(pk=self.instance.pk).exists():
                    raise forms.ValidationError(f"Ya existe una partida con este nombre en el capítulo {capitulo.codigo}")
            else:
                if Partida.objects.filter(nombre__iexact=nombre, capitulo=capitulo).exists():
                    raise forms.ValidationError(f"Ya existe una partida con este nombre en el capítulo {capitulo.codigo}")
        
        return nombre
    
    def clean(self):
        """Validación general del formulario"""
        cleaned_data = super().clean()
        
        # Verificar que existan capítulos antes de guardar
        if not self.hay_capitulos:
            raise forms.ValidationError(
                "No puedes crear una partida porque no hay capítulos registrados. "
                "Primero debes crear al menos un capítulo."
            )
        
        return cleaned_data

# Form para el logo

# En tu forms.py, actualiza la clase CambiarLogoForm:

class CambiarLogoForm(forms.ModelForm):
    """
    Formulario para que el usuario pueda cambiar su logo personalizado
    y también el nombre y lema de su empresa
    """
    class Meta:
        model = Usuario
        fields = ['logo', 'nombre_empresa', 'lema_empresa']
        widgets = {
            'logo': forms.FileInput(attrs={
                'accept': 'image/*',
                'class': 'file-input'
            }),
            'nombre_empresa': forms.TextInput(attrs={
                'placeholder': 'Ej: CBTA 285, Mi Empresa S.A. de C.V.',
                'class': 'text-input'
            }),
            'lema_empresa': forms.TextInput(attrs={
                'placeholder': 'Ej: Organiza, clasifica, descarga y crece',
                'class': 'text-input'
            }),
        }
        labels = {
            'logo': 'Logo personalizado',
            'nombre_empresa': 'Nombre de tu empresa',
            'lema_empresa': 'Nombre especifico o lema o frase',
        }
        help_texts = {
            'logo': 'Formatos permitidos: JPG, PNG, GIF. Tamaño recomendado: 200x200px',
            'nombre_empresa': 'Este nombre aparecerá en tu dashboard',
            'lema_empresa': 'Una frase corta que te identifique',
        }
    
    def clean_logo(self):
        logo = self.cleaned_data.get('logo')
        
        if logo:
            # Validar tamaño máximo (2MB)
            if logo.size > 2 * 1024 * 1024:
                raise forms.ValidationError("La imagen no debe superar los 2MB")
            
            # Validar extensiones permitidas
            ext = logo.name.split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'gif', 'svg']:
                raise forms.ValidationError(
                    "Formato no permitido. Usa: JPG, PNG, GIF o SVG"
                )
        
        return logo
    
    def clean_nombre_empresa(self):
        nombre = self.cleaned_data.get('nombre_empresa')
        if nombre and len(nombre) > 100:
            raise forms.ValidationError("El nombre no puede tener más de 100 caracteres")
        return nombre
    
    def clean_lema_empresa(self):
        lema = self.cleaned_data.get('lema_empresa')
        if lema and len(lema) > 200:
            raise forms.ValidationError("El lema no puede tener más de 200 caracteres")
        return lema

# Agrega esto al final de tu archivo forms.py, después de la clase CambiarLogoForm

class RestaurarLogoForm(forms.Form):
    """
    Formulario simple para confirmar restauración del logo original
    """
    confirmar = forms.BooleanField(
        required=True,
        widget=forms.HiddenInput(),
        initial=True
    )

