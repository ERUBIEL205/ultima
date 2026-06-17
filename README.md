# Sistema de Gestión de Facturas y Pólizas

Proyecto desarrollado con **Django** para gestionar facturas XML/PDF, clasificarlas por partidas contables y generar concentrados mensuales.

---

## 1) Requisitos

Antes de iniciar debes tener instalado:

- Python 3.10 o superior
- Git
- pip
- **(Windows)** Excel instalado si vas a usar la exportación a Excel con `xlwings`

---

## 2) Clonar el repositorio

```bash
git clone https://github.com/TU-USUARIO/TU-REPOSITORIO.git
cd TU-REPOSITORIO
```

---

## 3) Crear entorno virtual

Windows:

```bash
python -m venv venv
```

Activar entorno:

```bash
venv\Scripts\activate
```

---

## 4) Instalar dependencias

```bash
pip install -r requirements.txt
```

---

## 5) Configurar base de datos (MySQL)

El proyecto usa **MySQL** (ver `proyecto/settings.py`):

- `ENGINE`: `django.db.backends.mysql`
- `NAME`: `app_bd`
- `USER`: `root`
- `PASSWORD`:'contraeña'
- `HOST`: `localhost`
- `PORT`: `3306`

### Pasos

1. Crear la base de datos `app_bd`(o cambiar `NAME` en `settings.py`)
2. Ajustar usuario/contraseña/host si hace falta en `proyecto/settings.py`
3. Aplicar migraciones:

```bash
python manage.py migrate
```

---

## 6) Crear superusuario (opcional)

```bash
python manage.py createsuperuser
```

---

## 7) Comandos de inicialización de datos

### 7.1) Importar concentrado Excel → BD

Se usa el comando `importar_concentrado`, que carga **el archivo fijo**:

- `data/concentrado.xlsx`

Y crea/relaciona:

- `Capitulo`
- `Partida` (vinculada por `capitulo`)

Comando:

```bash
python manage.py importar_concentrado
```

> Nota: este comando asume una estructura específica del Excel (ver `usuarios/management/commands/importar_concentrado.py`). Si cambias el archivo o su formato, tendrás que ajustar el comando.

### 7.2) Cargar palabras clave (keywords) para búsqueda

Las keywords se usan para mejorar la búsqueda de partidas en el flujo de clasificación (ver `usuarios/views.py`).

Comando:

```bash
python manage.py cargar_keywords
```

> Nota: este command actualiza el campo `keywords` de `Partida` usando un diccionario interno.

---

## 8) Ejecutar servidor

```bash
python manage.py runserver
```

Abrir en el navegador:

```
http://127.0.0.1:8000
```

---

## 9) Funcionalidades del sistema

- Registro y login de usuarios
- Subida de facturas XML y PDF
- Extracción automática de datos del XML (CFDI)
- Clasificación por partidas y capítulos
- Generación de concentrado mensual
- Panel por usuario
- Generación de pólizas / reportes PDF usando plantillas que extienden `easy_pdf/base.html`
- Exportaciones Excel (para póliza / informes) usando `xlwings` (requiere Excel en Windows)

---

## 10) Estructura del proyecto

```
proyecto/
│
├── usuarios/
├── templates/
├── static/
├── media/
├── manage.py
└── requirements.txt
```

---

## 11) Notas importantes

- La carpeta **media/** contiene archivos cargados por usuarios y no se sube a Git.
- Cada usuario puede ver únicamente sus propias facturas.

---

## Autor

Proyecto académico desarrollado para automatización de clasificación de facturas y generación de pólizas contables.

