from math import ceil

from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class RHPagination(PageNumberPagination):
    """Mesmo contrato de paginação usado nas aulas (Aula 25)."""

    page_size_query_param = "page_size"
    max_page_size = 100

    def paginate_queryset(self, queryset, request, view=None):
        self.request = request
        page_size_param = request.query_params.get(self.page_size_query_param)
        if page_size_param is not None:
            try:
                if int(page_size_param) > self.max_page_size:
                    raise ValidationError(
                        {"page_size": "O campo page_size não pode passar de 100."}
                    )
            except ValueError:
                pass  # valor não numérico: usa o tamanho padrão

        page_size = self.get_page_size(request)
        self.paginator = self.django_paginator_class(queryset, page_size)
        try:
            self.page_number = int(request.query_params.get(self.page_query_param, 1))
        except ValueError:
            raise ValidationError({"page": "Informe um número inteiro positivo."})
        if self.page_number < 1:
            raise ValidationError({"page": "Informe um número inteiro positivo."})

        self.total_pages = ceil(self.paginator.count / page_size)
        if self.page_number > self.total_pages:
            return []  # página além do fim: 200 com lista vazia
        return list(self.paginator.page(self.page_number))

    def get_paginated_response(self, data):
        return Response({
            "page": self.page_number,
            "page_size": self.paginator.per_page,
            "total_pages": self.total_pages,
            "results": data,
        })

    def get_paginated_response_schema(self, schema):
        # Faz o Swagger mostrar o formato real da resposta.
        return {
            "type": "object",
            "properties": {
                "page": {"type": "integer", "example": 1},
                "page_size": {"type": "integer", "example": 10},
                "total_pages": {"type": "integer", "example": 3},
                "results": schema,
            },
        }
