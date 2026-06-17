import openpyxl
from django.core.management.base import BaseCommand
from usuarios.models import Capitulo, Partida


class Command(BaseCommand):

    def handle(self, *args, **kwargs):

        archivo = 'data/concentrado.xlsx'

        wb = openpyxl.load_workbook(archivo)
        ws = wb.active

        for fila in ws.iter_rows(min_row=2, values_only=True):

            capitulo = str(fila[0]).strip()
            nom_capitulo = str(fila[1]).strip()
            partida = str(fila[2]).strip()
            nom_partida = str(fila[3]).strip()

            capitulo, created = Capitulo.objects.get_or_create(
                codigo=capitulo,
                defaults={'nombre': nom_capitulo}
            )

            Partida.objects.get_or_create(
                codigo=partida,
                defaults={
                    'nombre': nom_partida,
                    'capitulo': capitulo
                }
            )

        self.stdout.write(self.style.SUCCESS('IMPORTADO CORRECTAMENTE'))