"""Customize Django Admin branding and hide internal technical token tables."""

from django.contrib import admin
from django.contrib.auth.models import Group
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

admin.site.site_header = "StockFlow — Panel Techniczny"
admin.site.site_title = "StockFlow Admin"
admin.site.index_title = "Zarządzanie platformą StockFlow"

for _internal_model in (Group, OutstandingToken, BlacklistedToken):
    if admin.site.is_registered(_internal_model):
        admin.site.unregister(_internal_model)
