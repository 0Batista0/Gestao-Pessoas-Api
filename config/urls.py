from django.contrib import admin
from django.templatetags.static import static
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from rh import views

router = DefaultRouter()
router.register("departamentos", views.DepartamentoViewSet, basename="departamento")
router.register("cargos", views.CargoViewSet, basename="cargo")
router.register("colaboradores", views.ColaboradorViewSet, basename="colaborador")
router.register("ferias", views.SolicitacaoFeriasViewSet, basename="ferias")


class FrontendView(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return static("rh/index.html")


urlpatterns = [
    path("", FrontendView.as_view()),
    path("admin/", admin.site.urls),
    path("api/auth/login/", obtain_auth_token, name="login"),
    path("api/auth/logout/", views.logout, name="logout"),
    path("api/auth/me/", views.usuario_atual, name="me"),
    path("api/", include(router.urls)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
