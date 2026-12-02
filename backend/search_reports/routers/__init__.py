from search_reports.routers.event_search_router import router as eventSearchRouter
from search_reports.routers.report_router import router as reportRouter

# TODO(architekci): routery Modulu 6 do podpiecia w backend/main.py. Sciezki sa
#  takie jak w openapi.yml (/event, ...), a adres serwera w openapi.yml konczy sie
#  na /v1, wiec proponujemy (tak samo jak M3):
#      from search_reports.routers import routers as searchReportsRouters
#      for router in searchReportsRouters:
#          app.include_router(router, prefix="/v1")
#  Trzeba tez podpiac getPermissions z search_reports/permissions.py do modulu 3.
routers = [eventSearchRouter, reportRouter]
