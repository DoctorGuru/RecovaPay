from django.http import HttpResponseRedirect, HttpResponseNotFound
from django.views import View

from apps.recovery.links.models import RecoveryLink, RecoveryLinkClick
from apps.recovery.models import Recovery


class RecoveryLinkRedirectView(View):

    def get(self, request, token):
        try:
            link = RecoveryLink.objects.select_related().get(token=token)
        except RecoveryLink.DoesNotExist:
            return HttpResponseNotFound()

        # ------------------------
        # TRACK CLICK
        # ------------------------
        RecoveryLinkClick.objects.create(
            link=link,
            ip_address=self._get_ip(request),
            user_agent=request.headers.get("User-Agent"),
        )

        # ------------------------
        # REDIRECT TO PAYMENT PAGE
        # ------------------------
        try:
            recovery = Recovery.objects.get(id=link.recovery_id)
            return HttpResponseRedirect(recovery.payment_link)
        except Recovery.DoesNotExist:
            return HttpResponseNotFound()

    def _get_ip(self, request):
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            return xff.split(",")[0]
        return request.META.get("REMOTE_ADDR")