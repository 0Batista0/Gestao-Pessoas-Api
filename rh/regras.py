"""Regras de negócio de férias.

Ficam separadas porque são usadas em dois momentos: ao criar/editar uma
solicitação (serializer) e ao aprová-la (view).

Observação: é um modelo didático, inspirado na CLT, mas simplificado.
"""

from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import SolicitacaoFerias

ANTECEDENCIA_MINIMA_DIAS = 30
DURACAO_MINIMA_DIAS = 5
DURACAO_MAXIMA_DIAS = 30
DIAS_FERIAS_POR_ANO = 30

Status = SolicitacaoFerias.Status


def erro(campo, mensagem):
    """Responde 400 no formato {"campo": ["mensagem"]}."""
    raise ValidationError({campo: [mensagem]})


def completa_um_ano(data_admissao):
    """Data em que o colaborador completa 12 meses de empresa."""
    try:
        return data_admissao.replace(year=data_admissao.year + 1)
    except ValueError:  # admitido em 29/02
        return data_admissao.replace(year=data_admissao.year + 1, month=3, day=1)


def saldo_disponivel(colaborador, ano, ignorar_id=None):
    """30 dias por ano, menos o que já está pendente ou aprovado."""
    solicitacoes = SolicitacaoFerias.objects.filter(
        colaborador=colaborador,
        data_inicio__year=ano,
        status__in=(Status.PENDENTE, Status.APROVADA),
    ).exclude(pk=ignorar_id)
    return DIAS_FERIAS_POR_ANO - sum(s.dias for s in solicitacoes)


def validar_periodo(colaborador, data_inicio, data_fim, ignorar_id=None):
    """Regras que valem para criar, editar e aprovar."""
    if not colaborador.ativo:
        erro("colaborador", "Colaborador inativo não pode tirar férias.")

    if data_fim < data_inicio:
        erro("data_fim", "A data final não pode ser anterior à data inicial.")

    dias = (data_fim - data_inicio).days + 1
    if not DURACAO_MINIMA_DIAS <= dias <= DURACAO_MAXIMA_DIAS:
        erro(
            "data_fim",
            f"O período deve ter entre {DURACAO_MINIMA_DIAS} e "
            f"{DURACAO_MAXIMA_DIAS} dias (informado: {dias}).",
        )

    liberado_em = completa_um_ano(colaborador.data_admissao)
    if data_inicio < liberado_em:
        erro(
            "data_inicio",
            "Período aquisitivo incompleto: férias liberadas a "
            f"partir de {liberado_em:%d/%m/%Y}.",
        )

    conflito_proprio = SolicitacaoFerias.objects.filter(
        colaborador=colaborador,
        status__in=(Status.PENDENTE, Status.APROVADA),
        data_inicio__lte=data_fim,
        data_fim__gte=data_inicio,
    ).exclude(pk=ignorar_id)
    if conflito_proprio.exists():
        erro("data_inicio", "O colaborador já possui uma solicitação neste período.")

    saldo = saldo_disponivel(colaborador, data_inicio.year, ignorar_id)
    if dias > saldo:
        erro(
            "data_fim",
            f"Saldo insuficiente em {data_inicio.year}: "
            f"disponível {saldo} dia(s), solicitado {dias}.",
        )

    validar_limite_departamento(colaborador, data_inicio, data_fim, ignorar_id)


def validar_limite_departamento(colaborador, data_inicio, data_fim, ignorar_id=None):
    """Impede que o departamento fique com gente demais de férias no mesmo dia."""
    departamento = colaborador.departamento
    aprovadas = list(
        SolicitacaoFerias.objects.filter(
            colaborador__departamento=departamento,
            colaborador__ativo=True,
            status=Status.APROVADA,
            data_inicio__lte=data_fim,
            data_fim__gte=data_inicio,
        ).exclude(pk=ignorar_id).exclude(colaborador=colaborador)
    )

    # Confere dia a dia (no máximo 30): duas férias que não se cruzam
    # entre si não devem ser somadas.
    dia = data_inicio
    while dia <= data_fim:
        ausentes = sum(1 for f in aprovadas if f.data_inicio <= dia <= f.data_fim)
        if ausentes >= departamento.limite_ferias_simultaneas:
            erro(
                "data_inicio",
                f"Conflito no departamento {departamento.sigla}: em "
                f"{dia:%d/%m/%Y} o limite de "
                f"{departamento.limite_ferias_simultaneas} pessoa(s) "
                "de férias já foi atingido.",
            )
        dia += timedelta(days=1)


def validar_antecedencia(data_inicio):
    """Vale apenas para criar ou editar o pedido, não para aprovar."""
    minimo = timezone.localdate() + timedelta(days=ANTECEDENCIA_MINIMA_DIAS)
    if data_inicio < minimo:
        erro(
            "data_inicio",
            f"Solicite com pelo menos {ANTECEDENCIA_MINIMA_DIAS} dias "
            f"de antecedência (a partir de {minimo:%d/%m/%Y}).",
        )
