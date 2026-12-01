from django.db import transaction
from django.db.models import ProtectedError
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.decorators import action, api_view
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from . import regras
from .filters import (
    CargoFilter,
    ColaboradorFilter,
    DepartamentoFilter,
    SolicitacaoFeriasFilter,
)
from .models import Cargo, Colaborador, Departamento, SolicitacaoFerias
from .serializers import (
    CargoSerializer,
    ColaboradorSerializer,
    DepartamentoSerializer,
    SolicitacaoFeriasSerializer,
)

Status = SolicitacaoFerias.Status


def conflito(mensagem):
    """409: o pedido é válido, mas o estado atual do registro não permite."""
    return Response({"detail": mensagem}, status=status.HTTP_409_CONFLICT)


class ProtegidoMixin:
    """Troca o erro 500 por 409 ao apagar um registro que está em uso."""

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return conflito("Não é possível excluir: há registros vinculados.")


class DepartamentoViewSet(ProtegidoMixin, ModelViewSet):
    queryset = Departamento.objects.all()
    serializer_class = DepartamentoSerializer
    permission_classes = (IsAuthenticatedOrReadOnly,)  # leitura é pública
    filterset_class = DepartamentoFilter
    search_fields = ("nome", "sigla", "descricao")
    ordering_fields = ("id", "nome", "sigla", "limite_ferias_simultaneas")


class CargoViewSet(ProtegidoMixin, ModelViewSet):
    queryset = Cargo.objects.all()
    serializer_class = CargoSerializer
    permission_classes = (IsAuthenticatedOrReadOnly,)  # leitura é pública
    filterset_class = CargoFilter
    search_fields = ("nome",)
    ordering_fields = ("id", "nome", "nivel", "salario_minimo", "salario_maximo")


class ColaboradorViewSet(ProtegidoMixin, ModelViewSet):
    # select_related evita uma consulta extra por linha da listagem.
    queryset = Colaborador.objects.select_related("departamento", "cargo")
    serializer_class = ColaboradorSerializer
    filterset_class = ColaboradorFilter
    search_fields = ("nome", "email", "cargo__nome", "departamento__nome")
    ordering_fields = ("id", "nome", "salario", "data_admissao")

    @extend_schema(
        parameters=[],
        responses=inline_serializer("Saldo", {
            "colaborador": serializers.IntegerField(),
            "ano": serializers.IntegerField(),
            "saldo_dias": serializers.IntegerField(),
        }),
    )
    @action(detail=True, methods=["get"], url_path="saldo-ferias", filter_backends=())
    def saldo_ferias(self, request, pk=None):
        colaborador = self.get_object()
        try:
            ano = int(request.query_params.get("ano", timezone.localdate().year))
            if not 1900 <= ano <= 2200:
                raise ValueError
        except ValueError:
            raise serializers.ValidationError({"ano": "Informe um ano válido."})
        return Response({
            "colaborador": colaborador.pk,
            "ano": ano,
            "saldo_dias": regras.saldo_disponivel(colaborador, ano),
        })


class SolicitacaoFeriasViewSet(ModelViewSet):
    queryset = SolicitacaoFerias.objects.select_related(
        "colaborador__departamento", "avaliado_por"
    )
    serializer_class = SolicitacaoFeriasSerializer
    permission_classes = (IsAuthenticated,)
    filterset_class = SolicitacaoFeriasFilter
    search_fields = ("colaborador__nome", "colaborador__email", "observacao")
    ordering_fields = ("id", "data_inicio", "data_fim", "criado_em", "status")

    def update(self, request, *args, **kwargs):
        if self.get_object().status != Status.PENDENTE:
            return conflito("Somente solicitações pendentes podem ser editadas.")
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if self.get_object().status == Status.APROVADA:
            return conflito("Férias aprovadas não podem ser excluídas; cancele antes.")
        return super().destroy(request, *args, **kwargs)

    def _mudar_status(self, solicitacao, novo_status):
        solicitacao.status = novo_status
        solicitacao.avaliado_por = self.request.user  # usuário do token
        solicitacao.avaliado_em = timezone.now()
        solicitacao.save()
        return Response(self.get_serializer(solicitacao).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    @transaction.atomic
    def aprovar(self, request, pk=None):
        solicitacao = self.get_object()
        if solicitacao.status != Status.PENDENTE:
            return conflito("Somente solicitações pendentes podem ser aprovadas.")
        if solicitacao.data_inicio < timezone.localdate():
            return conflito("O período já começou; não é possível aprovar.")
        # Revalida: a situação pode ter mudado desde a criação do pedido.
        regras.validar_periodo(
            solicitacao.colaborador,
            solicitacao.data_inicio,
            solicitacao.data_fim,
            ignorar_id=solicitacao.pk,
        )
        return self._mudar_status(solicitacao, Status.APROVADA)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def rejeitar(self, request, pk=None):
        solicitacao = self.get_object()
        if solicitacao.status != Status.PENDENTE:
            return conflito("Somente solicitações pendentes podem ser rejeitadas.")
        return self._mudar_status(solicitacao, Status.REJEITADA)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        solicitacao = self.get_object()
        if solicitacao.status not in (Status.PENDENTE, Status.APROVADA):
            return conflito("Esta solicitação não pode mais ser cancelada.")
        if (solicitacao.status == Status.APROVADA
                and solicitacao.data_inicio <= timezone.localdate()):
            return conflito("Férias já iniciadas não podem ser canceladas.")
        return self._mudar_status(solicitacao, Status.CANCELADA)


@extend_schema(responses=inline_serializer("Usuario", {
    "id": serializers.IntegerField(),
    "username": serializers.CharField(),
}))
@api_view(["GET"])
def usuario_atual(request):
    """Mostra quem a API identificou a partir do token."""
    return Response({"id": request.user.id, "username": request.user.username})


@extend_schema(request=None, responses={204: None})
@api_view(["POST"])
def logout(request):
    """Apaga o token; será preciso fazer login novamente."""
    if request.auth:
        request.auth.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
