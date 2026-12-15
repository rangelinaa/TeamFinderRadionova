from urllib.parse import urlencode

from django.core.paginator import Paginator

from .constants import ITEMS_PER_PAGE


def paginate(request, queryset, per_page=ITEMS_PER_PAGE):
    paginator = Paginator(queryset, per_page)
    page_obj = paginator.get_page(request.GET.get("page"))
    page_range = list(paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1))
    params = request.GET.copy()
    params.pop("page", None)
    return {
        "page_obj": page_obj,
        "page_range": page_range,
        "query_string": urlencode(params, doseq=True),
    }
