import os
import yaml
import requests
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_GET
from django.views.decorators.csrf import csrf_exempt
from graphene_django.views import GraphQLView

@require_GET
def get_services(request):
    yaml_path = os.path.join(os.path.dirname(__file__), "gateway-config.yaml")
    with open(yaml_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    return JsonResponse(config.get("services", {}))


# GARDEZ tout le reste (get_services, proxy_graphql, graphql_no_csrf)
# REMPLACEZ SEULEMENT la fonction proxy_service par celle-ci :

@csrf_exempt  # ⬅️ AJOUT : Important pour supporter POST
def proxy_service(request, service_name):
    yaml_path = os.path.join(os.path.dirname(__file__), "gateway-config.yaml")
    with open(yaml_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    services = config.get("services", {})
    if service_name not in services:
        return HttpResponse("Service not found", status=404)

    service_url = services[service_name]["url"]
    
    # ⬇️ AJOUT : Support GET et POST
    try:
        if request.method == "GET":
            response = requests.get(service_url, timeout=10)
            return JsonResponse(response.json(), safe=False)
        
        elif request.method == "POST":
            import json
            body = json.loads(request.body.decode("utf-8"))
            response = requests.post(
                service_url,
                json=body,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            return JsonResponse(response.json(), safe=False)
        
        else:
            return HttpResponse(f"Method {request.method} not allowed", status=405)
            
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

# -----------------------------------------------------------
# 🔥 LE PROXY GRAPHQL – AVEC CSRF EXEMPT OBLIGATOIRE
# -----------------------------------------------------------
@csrf_exempt
def proxy_graphql(request):
    if request.method != "POST":
        return HttpResponse("Only POST allowed", status=405)

    yaml_path = os.path.join(os.path.dirname(__file__), "gateway-config.yaml")
    with open(yaml_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    graphql_url = config["services"]["graphql_service"]["url"]

    try:
        # Récupère le JSON envoyé par Postman
        import json
        body = json.loads(request.body.decode("utf-8"))

        # Envoie vers vrai service GraphQL
        response = requests.post(
            graphql_url,
            json=body,
            headers={"Content-Type": "application/json"},
            timeout=10  # Timeout de sécurité
        )
        
        # Vérifier le status code
        if response.status_code != 200:
            return JsonResponse({
                "error": f"Service GraphQL error: {response.status_code}",
                "details": response.text
            }, status=response.status_code)
        
        # Essayer de parser la réponse JSON
        try:
            return JsonResponse(response.json(), safe=False)
        except json.JSONDecodeError:
            return JsonResponse({
                "error": "Invalid JSON response from GraphQL service",
                "response_text": response.text,
                "status_code": response.status_code
            }, status=502)
            
    except json.JSONDecodeError as e:
        return JsonResponse({
            "error": "Invalid JSON in request body",
            "details": str(e)
        }, status=400)
    except requests.exceptions.RequestException as e:
        return JsonResponse({
            "error": "Failed to connect to GraphQL service",
            "details": str(e),
            "graphql_url": graphql_url
        }, status=503)
    except Exception as e:
        return JsonResponse({
            "error": "Unexpected error",
            "details": str(e)
        }, status=500)


@csrf_exempt
def graphql_no_csrf(request):
    view = GraphQLView.as_view(graphiql=True)
    return view(request)