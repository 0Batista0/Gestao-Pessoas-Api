from django.contrib import admin

from .models import Cargo, Colaborador, Departamento, SolicitacaoFerias


@admin.register(Departamento)
class DepartamentoAdmin(admin.ModelAdmin):
    list_display = ("id", "sigla", "nome", "limite_ferias_simultaneas")
    search_fields = ("nome", "sigla")


@admin.register(Cargo)
class CargoAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "nivel", "salario_minimo", "salario_maximo")
    list_filter = ("nivel",)
    search_fields = ("nome",)


@admin.register(Colaborador)
class ColaboradorAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "departamento", "cargo", "ativo")
    list_filter = ("departamento", "ativo")
    search_fields = ("nome", "email")


# O Admin não executa as regras de férias (elas estão na API),
# por isso as solicitações aparecem aqui apenas para consulta.
@admin.register(SolicitacaoFerias)
class SolicitacaoFeriasAdmin(admin.ModelAdmin):
    list_display = ("id", "colaborador", "data_inicio", "data_fim", "status")
    list_filter = ("status",)
    search_fields = ("colaborador__nome",)
    date_hierarchy = "data_inicio"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
