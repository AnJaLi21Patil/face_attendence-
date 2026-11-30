from django.conf import settings


def organisation(request):
    return {"ORGANISATION_NAME": settings.ORGANISATION_NAME}
