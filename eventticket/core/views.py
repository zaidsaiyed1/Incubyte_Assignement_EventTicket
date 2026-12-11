from django.http import HttpResponse
from django.views.decorators.http import require_safe


@require_safe
def home(request):
    """Return the starter welcome response for safe HTTP requests."""
    return HttpResponse('Hello, welcome to the Event Ticketing System!')



