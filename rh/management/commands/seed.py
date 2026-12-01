from datetime import date

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from rh.models import Cargo, Colaborador, Departamento, SolicitacaoFerias

USUARIO = "rh_admin"
SENHA = "rh-demo-2026"  # credencial pública, apenas para demonstração local


class Command(BaseCommand):
    help = "Cria o usuário de teste e dados de demonstração."

    @transaction.atomic
    def handle(self, *args, **options):
        usuario, criado = User.objects.get_or_create(
            username=USUARIO, defaults={"is_staff": True, "is_superuser": True}
        )
        if criado:
            usuario.set_password(SENHA)
            usuario.save()

        if Departamento.objects.exists():
            self.stdout.write("Já há dados no banco; nada foi alterado.")
            return

        ti, rh, fin, com = [
            Departamento.objects.create(
                nome=nome, sigla=sigla, descricao=descricao,
                limite_ferias_simultaneas=limite,
            )
            for nome, sigla, descricao, limite in [
                ("Tecnologia da Informação", "TI", "Sistemas e infraestrutura", 1),
                ("Recursos Humanos", "RH", "Gestão de pessoas", 1),
                ("Financeiro", "FIN", "Contas e orçamento", 1),
                ("Comercial", "COM", "Vendas e relacionamento", 2),
            ]
        ]

        dev_jr, dev_pl, dev_sr, analista_rh, analista_fin, vendedor, gerente = [
            Cargo.objects.create(
                nome=nome, nivel=nivel, salario_minimo=minimo, salario_maximo=maximo
            )
            for nome, nivel, minimo, maximo in [
                ("Desenvolvedor Júnior", "JUNIOR", 3000, 5000),
                ("Desenvolvedor Pleno", "PLENO", 5000, 9000),
                ("Desenvolvedor Sênior", "SENIOR", 9000, 15000),
                ("Analista de RH", "PLENO", 3500, 7000),
                ("Analista Financeiro", "PLENO", 4000, 8000),
                ("Vendedor", "JUNIOR", 2500, 6000),
                ("Gerente", "GESTAO", 10000, 20000),
            ]
        ]

        hoje = timezone.localdate()
        pessoas = [
            ("Ana Souza", ti, dev_sr, 11000, 40, date(2020, 3, 2), True),
            ("Bruno Lima", ti, dev_pl, 6500, 40, date(2022, 7, 11), True),
            ("Carla Mendes", ti, dev_jr, 3800, 40, date(2023, 1, 9), True),
            ("Diego Rocha", rh, analista_rh, 4500, 44, date(2021, 5, 3), True),
            ("Elisa Martins", rh, gerente, 12500, 44, date(2018, 9, 17), True),
            ("Fabio Nunes", fin, analista_fin, 5200, 44, date(2022, 2, 1), True),
            ("Gabriela Alves", fin, analista_fin, 4800, 30, date(2023, 8, 21), True),
            ("Henrique Costa", com, vendedor, 3100, 44, date(2021, 11, 8), True),
            ("Isabela Ramos", com, vendedor, 3400, 44, date(2024, 4, 15), True),
            ("João Pereira", com, gerente, 11000, 44, date(2019, 6, 24), True),
            # Casos para demonstrar as regras:
            ("Karina Duarte", ti, dev_jr, 3200, 40, hoje, True),  # recém-admitida
            ("Lucas Farias", com, vendedor, 2900, 44, date(2022, 10, 3), False),  # inativo
        ]
        colaboradores = {}
        for nome, depto, cargo, salario, carga, admissao, ativo in pessoas:
            email = nome.split()[0].lower().replace("ã", "a") + "@empresa.exemplo"
            colaboradores[nome.split()[0]] = Colaborador.objects.create(
                nome=nome, email=email, departamento=depto, cargo=cargo,
                salario=salario, carga_horaria_semanal=carga,
                data_admissao=admissao, ativo=ativo,
            )

        # Férias no ano que vem, para as datas continuarem futuras.
        ano = hoje.year + 1
        for nome, inicio, fim, status, observacao in [
            ("Ana", date(ano, 3, 1), date(ano, 3, 15), "APROVADA", "Viagem em família"),
            ("Bruno", date(ano, 3, 10), date(ano, 3, 19), "PENDENTE", "Conflita com a Ana"),
            ("Diego", date(ano, 5, 3), date(ano, 5, 22), "PENDENTE", "Descanso"),
            ("Henrique", date(ano, 7, 5), date(ano, 7, 14), "APROVADA", "Férias de julho"),
        ]:
            SolicitacaoFerias.objects.create(
                colaborador=colaboradores[nome], data_inicio=inicio, data_fim=fim,
                status=status, observacao=observacao,
                avaliado_por=usuario if status == "APROVADA" else None,
                avaliado_em=timezone.now() if status == "APROVADA" else None,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Dados criados. Login de teste: {USUARIO} / {SENHA}"
        ))
