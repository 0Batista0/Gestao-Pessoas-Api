from django.conf import settings
from django.db import models


class Departamento(models.Model):
    nome = models.CharField(max_length=80, unique=True)
    sigla = models.CharField(max_length=10, unique=True)
    descricao = models.CharField(max_length=300, blank=True)
    # Quantas pessoas do departamento podem estar de férias no mesmo dia.
    limite_ferias_simultaneas = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ("id",)

    def __str__(self):
        return f"{self.sigla} - {self.nome}"


class Cargo(models.Model):
    class Nivel(models.TextChoices):
        JUNIOR = "JUNIOR", "Júnior"
        PLENO = "PLENO", "Pleno"
        SENIOR = "SENIOR", "Sênior"
        GESTAO = "GESTAO", "Gestão"

    nome = models.CharField(max_length=80, unique=True)
    nivel = models.CharField(max_length=10, choices=Nivel.choices)
    salario_minimo = models.DecimalField(max_digits=10, decimal_places=2)
    salario_maximo = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ("id",)

    def __str__(self):
        return self.nome


class Colaborador(models.Model):
    nome = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    # PROTECT: não é possível apagar um departamento/cargo que está em uso.
    departamento = models.ForeignKey(
        Departamento, on_delete=models.PROTECT, related_name="colaboradores"
    )
    cargo = models.ForeignKey(
        Cargo, on_delete=models.PROTECT, related_name="colaboradores"
    )
    salario = models.DecimalField(max_digits=10, decimal_places=2)
    carga_horaria_semanal = models.PositiveSmallIntegerField(default=44)
    data_admissao = models.DateField()
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ("id",)
        verbose_name_plural = "colaboradores"

    def __str__(self):
        return self.nome


class SolicitacaoFerias(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "PENDENTE", "Pendente"
        APROVADA = "APROVADA", "Aprovada"
        REJEITADA = "REJEITADA", "Rejeitada"
        CANCELADA = "CANCELADA", "Cancelada"

    colaborador = models.ForeignKey(
        Colaborador, on_delete=models.PROTECT, related_name="ferias"
    )
    data_inicio = models.DateField()
    data_fim = models.DateField()
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDENTE
    )
    observacao = models.CharField(max_length=300, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    # Preenchidos quando um usuário autenticado aprova, rejeita ou cancela.
    avaliado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    avaliado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("id",)
        verbose_name = "solicitação de férias"
        verbose_name_plural = "solicitações de férias"

    @property
    def dias(self):
        # Início e fim contam como dias de férias.
        return (self.data_fim - self.data_inicio).days + 1

    def __str__(self):
        return f"{self.colaborador} ({self.data_inicio} a {self.data_fim})"
