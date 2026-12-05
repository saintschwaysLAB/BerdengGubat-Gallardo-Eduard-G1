from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("accounts/", include("accounts.urls")),
    path("", include("dashboard.urls")),
]

handler404 = "dashboard.views.custom_404"
handler500 = "dashboard.views.custom_500"