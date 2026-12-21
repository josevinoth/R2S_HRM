from django.urls import path

from apps.operations.views import PublicOfferDetailView, PublicOfferRespondView

urlpatterns = [
    path("offers/<uuid:token>/", PublicOfferDetailView.as_view(), name="public-offer-detail"),
    path("offers/<uuid:token>/respond/", PublicOfferRespondView.as_view(), name="public-offer-respond"),
]
