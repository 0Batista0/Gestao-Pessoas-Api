from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from . import regras
from .models import Cargo, Colaborador, Departamento, SolicitacaoFerias


def obrigatorios(*campos):
    """Torna os campos obrigatórios, para o PUT ser uma atualização completa."""
    return {campo: {"required": True} for campo in campos}


class DepartamentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Departamento
        fields = ("id", "nome", "sigla", "descricao", "limite_ferias_simultaneas")
        extra_kwargs = obrigatorios("descricao", "limite_ferias_simultaneas")

    def validate_nome(self, value):
        if len(value) < 2:
            raise serializers.ValidationError(
                "O nome deve possuir pelo menos 2 caracteres."
            )
        return value

    def validate_sigla(self, value):
        if not value.isalnum():
            raise serializers.ValidationError(
                "A sigla deve conter apenas letras e números."
            )
        return value.upper()

    def validate_limite_ferias_simultaneas(self, value):
        if value < 1:
            raise serializers.ValidationError("O limite deve ser pelo menos 1.")
        return value

    def validate(self, attrs):
        # A sigla é salva em maiúsculas, então a unicidade ignora a caixa.
        sigla = attrs.get("sigla")
        if sigla:
            outros = Departamento.objects.filter(sigla__iexact=sigla)
            if self.instance:
                outros = outros.exclude(pk=self.instance.pk)
            if outros.exists():
                raise serializers.ValidationError(
                    {"sigla": "Já existe um departamento com esta sigla."}
                )
        return attrs


class CargoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cargo
        fields = ("id", "nome", "nivel", "salario_minimo", "salario_maximo")

    def validate_nome(self, value):
        if len(value) < 3:
            raise serializers.ValidationError(
                "O nome do cargo deve possuir pelo menos 3 caracteres."
            )
        return value

    def validate_salario_minimo(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("O salário deve ser maior que zero.")
        return value

    def validate(self, attrs):
        # No PATCH um campo pode não vir: usa o valor já salvo.
        minimo = attrs.get("salario_minimo", getattr(self.instance, "salario_minimo", None))
        maximo = attrs.get("salario_maximo", getattr(self.instance, "salario_maximo", None))
        if maximo < minimo:
            raise serializers.ValidationError(
                {"salario_maximo": "Deve ser maior ou igual ao salário mínimo."}
            )
        if self.instance:
            fora = self.instance.colaboradores.exclude(salario__range=(minimo, maximo))
            if fora.exists():
                raise serializers.ValidationError({
                    "salario_minimo": f"A nova faixa deixaria {fora.count()} "
                                      "colaborador(es) fora dela."
                })
        return attrs


class ColaboradorSerializer(serializers.ModelSerializer):
    departamento_nome = serializers.CharField(source="departamento.nome", read_only=True)
    cargo_nome = serializers.CharField(source="cargo.nome", read_only=True)

    class Meta:
        model = Colaborador
        fields = (
            "id", "nome", "email", "departamento", "departamento_nome",
            "cargo", "cargo_nome", "salario", "carga_horaria_semanal",
            "data_admissao", "ativo",
        )
        extra_kwargs = obrigatorios("carga_horaria_semanal", "ativo")

    def validate_nome(self, value):
        if len(value) < 3:
            raise serializers.ValidationError(
                "O nome deve possuir pelo menos 3 caracteres."
            )
        return value

    def validate_carga_horaria_semanal(self, value):
        if not 1 <= value <= 44:
            raise serializers.ValidationError(
                "A carga horária semanal deve estar entre 1 e 44 horas."
            )
        return value

    def validate_data_admissao(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError(
                "A data de admissão não pode estar no futuro."
            )
        return value

    def validate(self, attrs):
        # Regra de negócio: o salário precisa respeitar a faixa do cargo.
        cargo = attrs.get("cargo", getattr(self.instance, "cargo", None))
        salario = attrs.get("salario", getattr(self.instance, "salario", None))
        if not cargo.salario_minimo <= salario <= cargo.salario_maximo:
            raise serializers.ValidationError({
                "salario": f"Para o cargo {cargo.nome}, o salário deve estar entre "
                           f"R$ {cargo.salario_minimo} e R$ {cargo.salario_maximo}."
            })
        return attrs


class SolicitacaoFeriasSerializer(serializers.ModelSerializer):
    colaborador_nome = serializers.CharField(source="colaborador.nome", read_only=True)
    departamento_sigla = serializers.CharField(
        source="colaborador.departamento.sigla", read_only=True
    )
    dias = serializers.IntegerField(read_only=True)
    avaliado_por = serializers.CharField(
        source="avaliado_por.username", read_only=True, default=None, allow_null=True
    )

    class Meta:
        model = SolicitacaoFerias
        fields = (
            "id", "colaborador", "colaborador_nome", "departamento_sigla",
            "data_inicio", "data_fim", "dias", "status", "observacao",
            "criado_em", "avaliado_por", "avaliado_em",
        )
        # O status só muda pelas ações aprovar, rejeitar e cancelar.
        read_only_fields = ("status", "criado_em", "avaliado_em")
        extra_kwargs = obrigatorios("observacao")

    def validate(self, attrs):
        def valor(campo):
            return attrs.get(campo, getattr(self.instance, campo, None))

        regras.validar_periodo(
            valor("colaborador"),
            valor("data_inicio"),
            valor("data_fim"),
            ignorar_id=getattr(self.instance, "pk", None),
        )
        regras.validar_antecedencia(valor("data_inicio"))
        return attrs
