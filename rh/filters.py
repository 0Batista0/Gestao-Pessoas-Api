from django_filters import rest_framework as filters

from .models import Cargo, Colaborador, Departamento, SolicitacaoFerias


class DepartamentoFilter(filters.FilterSet):
    sigla = filters.CharFilter(lookup_expr="iexact")

    class Meta:
        model = Departamento
        fields = ("sigla",)


class CargoFilter(filters.FilterSet):
    salario_a_partir_de = filters.NumberFilter(field_name="salario_minimo", lookup_expr="gte")
    salario_ate = filters.NumberFilter(field_name="salario_maximo", lookup_expr="lte")

    class Meta:
        model = Cargo
        fields = ("nivel",)


class ColaboradorFilter(filters.FilterSet):
    salario_minimo = filters.NumberFilter(field_name="salario", lookup_expr="gte")
    salario_maximo = filters.NumberFilter(field_name="salario", lookup_expr="lte")
    admitido_de = filters.DateFilter(field_name="data_admissao", lookup_expr="gte")
    admitido_ate = filters.DateFilter(field_name="data_admissao", lookup_expr="lte")

    class Meta:
        model = Colaborador
        fields = ("departamento", "cargo", "ativo", "carga_horaria_semanal")


class SolicitacaoFeriasFilter(filters.FilterSet):
    departamento = filters.NumberFilter(field_name="colaborador__departamento")
    inicio_de = filters.DateFilter(field_name="data_inicio", lookup_expr="gte")
    inicio_ate = filters.DateFilter(field_name="data_inicio", lookup_expr="lte")
    fim_ate = filters.DateFilter(field_name="data_fim", lookup_expr="lte")

    class Meta:
        model = SolicitacaoFerias
        fields = ("colaborador", "status")
