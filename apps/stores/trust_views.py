from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from .forms import TrustReportForm
from .models import Store


def trust_center_view(request):
    request.seo = {
        'title': 'Nunua Salama - Ulinzi wa Mnunuzi | Nunua Kwangu',
        'description': (
            'Jinsi Nunua Kwangu inavyothibitisha wauzaji, kufuatilia oda na '
            'kusaidia kutatua matatizo ya ununuzi mtandaoni Tanzania.'
        ),
    }
    return render(request, 'trust_center.html')


def report_problem_view(request):
    request.seo = {
        'title': 'Ripoti Tatizo la Ununuzi - Nunua Kwangu',
        'description': 'Ripoti tatizo la oda au duka kwa timu ya Nunua Kwangu.',
        'robots': 'noindex, nofollow',
    }

    initial = {}
    store_slug = request.GET.get('duka', '').strip()
    order_number = request.GET.get('oda', '').strip().upper()
    if store_slug:
        store = Store.objects.filter(slug=store_slug, is_active=True).first()
        if store:
            initial['store'] = store
    if order_number:
        initial['order_number'] = order_number

    if request.method == 'POST':
        form = TrustReportForm(request.POST)
        if form.data.get('website'):
            # Honeypot: bots get a normal-looking response, nothing is stored.
            return redirect(f"{reverse('report_problem')}?sent=1")
        if form.is_valid():
            report = form.save()
            messages.success(request, 'Ripoti yako imepokelewa. Timu yetu itakagua na kukujibu.')
            return redirect(f"{reverse('report_problem')}?sent=1&ref={report.reference}")
        messages.error(request, 'Tafadhali kagua taarifa ulizoingiza.')
    else:
        form = TrustReportForm(initial=initial)

    return render(request, 'report_problem.html', {
        'form': form,
        'sent': request.GET.get('sent') == '1',
        'reference': request.GET.get('ref', ''),
    })
