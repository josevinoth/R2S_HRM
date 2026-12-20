import csv
from django.http import HttpResponse


def csv_download_response(filename: str, headers: list, rows: list) -> HttpResponse:
    """Return an Excel-friendly UTF-8 BOM CSV HttpResponse for tabular exports."""
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return response
