from django.urls import path
from .views import get_services, proxy_service, proxy_graphql, graphql_no_csrf

urlpatterns = [
    path("gateway/services/", get_services, name="gateway_services"),
    path("gateway/graphql_service/", proxy_graphql),  # ⬆️ AVANT le pattern générique
    path("gateway/<str:service_name>/", proxy_service),  # ⬇️ En dernier
    path("graphql-test/", graphql_no_csrf),
]